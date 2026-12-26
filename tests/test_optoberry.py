import tempfile
import unittest
from unittest.mock import patch
from optoberry import database, prune
from protocol import *


class Bus:
    def __init__(self):
        self.sent = []
        self.buffer = b'\x05'
        self.temp = 200
        self.drop = False

    def write(self, data):
        self.sent.append(data)
        if data==b'\x16\0\0':
            self.buffer = b'\x06'
        elif data==b'\x04':
            self.buffer = b'\x05'
        elif data.startswith(b'A'):
            assert sum(data[1:-1])%256==data[-1]
            if data[3]==2:
                self.temp=int.from_bytes(data[7:-1],'little')
                if self.drop:
                    return
                value=b''
            else:
                value=b'\x20M' if data[4:6]==b'\0\xf8' else self.temp.to_bytes(2,'little')
            self.buffer=b'\x06'+packet(b'\x01'+data[3:7]+value)

    def read(self,n):
        data,self.buffer=self.buffer[:n],self.buffer[n:]
        return data

    def flush(self):
        pass


@patch('protocol.time.sleep',lambda _:None)
class Tests(unittest.TestCase):
    def setUp(self):
        self.db=database(':memory:')
        self.addCleanup(self.db.close)
        self.bus=Bus()
        self.c=Controller(self.bus)
        self.c.start()
        self.cfg={'allow':['room_normal'],'writes_enabled':True}
        self.msg=dict(name='room_normal',expected=20,target=21,created=int(time.time()))

    def change(self,**kwargs):
        return self.c.change(self.db,self.cfg,self.msg|kwargs)

    def test_roundtrip(self):
        self.assertEqual(self.bus.sent[1].hex(),'4105000100f80200')
        self.assertEqual(self.change(),'verified')
        self.assertEqual(self.bus.temp,210)
        self.assertEqual(self.change(),'duplicate_or_cooldown')
        self.assertEqual(sum(f.startswith(b'A\x07\0\x02') for f in self.bus.sent),1)
        self.c.close()

    def test_denials(self):
        for req in [dict(target=23),dict(target=21.0),dict(name='6000'),
                    dict(expected=19,target=20),dict(created=0),dict(created=int(time.time())+60)]:
            self.assertIn(self.change(**req),('invalid','disabled','stale'))
        self.cfg['allow']=[]
        self.assertEqual(self.change(),'disabled')
        self.cfg.update(allow=['room_normal'],writes_enabled=False)
        self.assertEqual(self.change(),'disabled')
        self.assertFalse(any(f.startswith(b'A\x07\0\x02') for f in self.bus.sent))

    def test_timeout(self):
        self.bus.drop=True
        with self.assertRaises(ValueError):
            self.change()
        self.assertEqual(self.change(),'locked')

    def test_bad_frame(self):
        for frame in ('0641070101200002B40000','0641070101200002B400DF','0641'):
            with self.assertRaises(ValueError):
                parse(bytes.fromhex(frame),1,'2001',2)

    def test_data(self):
        self.assertEqual(len(PLAN),51)
        self.assertEqual(decode('0101',b'\xf6\xff')[0],-1)
        self.assertIsNone(decode('1640',bytes(4))[0])
        self.assertEqual(decode('B410',b'\x64\0\x01'),(10,'bar','status:1'))
        self.db.executemany('INSERT INTO samples(utc) VALUES(?)',[(0,),(999999,)])
        prune(self.db,1000000)
        self.assertEqual(self.db.execute('SELECT utc FROM samples').fetchall(),[(999999,)])


if __name__=='__main__':
    unittest.main()
