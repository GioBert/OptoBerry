import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from publisher import attach_wo1c
from wo1c_live import Monitor, REVISION, read, demo, validated
from wo1c_discovery import discovery


class Bus:
    ready = True
    def __init__(self):
        self.calls = []

    def _exchange(self, op, k, n, payload):
        assert op == 1 and not payload
        self.calls.append(k)
        raw = {'00F8':REVISION,'1280':bytes.fromhex('1213b40026010011'),
               '1800':bytes.fromhex('2601'),'1180':bytes.fromhex('02010300b40000008001')}.get(k,bytes(3))
        assert len(raw) == n
        return raw


class LiveTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'wo1c.json'
        self.monitor=Monitor(self.path)
        self.bus=Bus()

    def test_round(self):
        for t in range(1000,1080):
            latest={k:dict(utc=t) for k in ('0480','16A4')}
            latest['0105']=dict(utc=t,quality='ok',value=30.5)
            with patch('wo1c_live.time.time',return_value=t):
                self.monitor.tick(self.bus,latest,t)
            if t==1020:
                self.assertNotIn('week',read(t,self.path))
        data=read(t,self.path)
        self.assertEqual((data['room'],data['flow'],data['delta']),(18,29.4,1.1))
        self.assertEqual(data['week'],['00'*24]*7)
        self.assertEqual(self.bus.calls[0],'00F8')
        self.assertEqual(self.bus.calls.count('9318'),1)
        self.assertEqual(self.bus.calls.count('934F'),1)
        self.assertNotIn('room',read(1300,self.path))
        self.assertFalse(read(100000,self.path))

    def test_guard(self):
        self.monitor.tick(self.bus,{},1)
        self.assertFalse(self.bus.calls)
        with patch.object(self.bus,'_exchange',return_value=bytes(8)):
            with self.assertRaises(ValueError):
                self.monitor.tick(self.bus,{k:dict(utc=time.time()) for k in ('0480','16A4')},5)
        self.assertFalse(self.path.exists())

    def test_partial(self):
        from wo1c_live import targets
        data=targets({'1280':(50,bytes.fromhex('1213b40026010011')),
                      '1800':(51,b'xx'),'1180':(55,bytes.fromhex('02010300b40000008001'))})
        self.assertEqual(data,dict(room=18,at=50))
        self.assertEqual(validated({'at':55,'room':float('nan'),'week_at':55,'week':['x']*7},55),{})

    def test_schedule(self):
        from wo1c_live import day_attributes
        day=day_attributes('00c003000002'+'000000'*6)
        self.assertEqual(day['provisional'],['00:00-24:00 [3]'])
        self.assertEqual(day['unresolved'],[2])
        self.assertEqual(len(day['raw']),48)

    def test_mqtt(self):
        payload={'old':1}
        for data in ('{','null','{}'):
            self.path.write_text(data)
            attach_wo1c(payload,7200,self.path)
            self.assertEqual(payload,{'old':1})
        self.path.write_text(json.dumps(demo(7200)))
        attach_wo1c(payload,7200,self.path)
        self.assertTrue(payload['wo1c']['week_at'].endswith('+00:00'))
        self.assertEqual(payload['old'],1)
        configs=discovery()
        self.assertEqual(len({c['unique_id'] for c in configs.values()}),3)
        self.assertTrue(all('command_topic' not in c for c in configs.values()))
