"""Synthetic read-only preference frames and independent expiry."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from protocol import Controller, packet
from wo1c_live import Monitor, REVISION, preference, read, PREFERENCES


def label(name):
    return b'\0\0'+name.encode('utf-16-le').ljust(40,b'\0')


class Preferences(unittest.TestCase):
    def test_identical_runtime_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'state.json'
            m = Monitor(path)
            m.state['preferences'] = {'7001':[100,'IT']}
            m.save()
            with patch.object(Path,'replace',side_effect=AssertionError):
                m.save()
            m.state['preferences']['7001'][0] += 1
            m.save()
            self.assertEqual(json.loads(path.read_bytes()),m.state)
            path.unlink()
            m.save()
            self.assertEqual(json.loads(path.read_bytes()),m.state)

    def test_decoding(self):
        self.assertEqual(preference('7001',b'\x09'),'IT')
        self.assertEqual(preference('7001',b'\x04'),'EN')
        self.assertEqual(preference('B200',bytes(6)),'C')
        self.assertEqual(preference('B200',bytes.fromhex('ffffff010000')),'F')
        self.assertEqual(preference('B280',label('Piano più alto')),'Piano più alto')
        for k,b in [('B280',label('a\0b')),('B280',label(' ')),('B280',bytes(40)+b'\0\xd8'),
                    ('7001',b'\x09\0'),('B200',bytes(5)),('B280',bytes(41))]:
            self.assertIsNone(preference(k,b))
        for k,n in PREFERENCES.items():
            self.assertIsNone(preference(k,b'\xff'*n))

    def test_long_frame_only_for_name(self):
        for key in ('B280','7001'):
            port=Mock()
            controller=Controller(port)
            controller.ready=True
            body=bytes.fromhex('0101'+key+'2a')+label('Test')
            frame=b'\x06'+packet(body)
            port.read.side_effect=[frame[:3],frame[3:]]
            if key=='B280':
                self.assertEqual(controller._exchange(1,key,42,b''),label('Test'))
            else:
                with self.assertRaises(ValueError):
                    controller._exchange(1,key,42,b'')
                self.assertEqual(port.read.call_count,1)

    def test_independent_expiry_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sample.json'
            p.write_text(json.dumps({'preferences':{'7001':[100,'IT'],'B280':[101,'Office'],
                'B200':[1901,'F'],'other':[102,'unexpected']}}))
            self.assertEqual(read(1900,p),{})
            self.assertEqual(read(1900,p,mqtt=True,preferences=True),{})
            self.assertEqual(set(read(1900,p,preferences=True)['preferences']),{'7001','B280'})
            self.assertEqual(set(read(1901,p,preferences=True)['preferences']),{'B200','B280'})
            self.assertEqual(read(3702,p,preferences=True),{})

    @patch('wo1c_live.time.time',return_value=100)
    def test_reader(self,clock):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'monitor.json'
            latest={k:{'utc':100} for k in ('0480','16A4')}
            bus=Mock(ready=True)
            bus._exchange.side_effect=[REVISION,b'\x09',ValueError(),label('Test')]
            m=Monitor(p,preferences=True)
            m.round=m.week=2000
            for i in range(10):
                m.tick(bus,latest,i)
            self.assertEqual([x.args for x in bus._exchange.call_args_list],
                [(1,'00F8',8,b''),*( (1,k,n,b'') for k,n in PREFERENCES.items())])
            self.assertEqual(read(100,p,preferences=True)['preferences'],
                             {'7001':[100,'IT'],'B280':[100,'Test']})
            bus._exchange.side_effect=[b'\xff']
            m.tick(bus,latest,901)
            self.assertNotIn('7001',read(100,p,preferences=True)['preferences'])
            self.assertFalse(Monitor(p).preference_due)
            bus._exchange.side_effect=[bytes(8)]
            with self.assertRaises(ValueError):
                Monitor(p,preferences=True).tick(bus,latest,0)
