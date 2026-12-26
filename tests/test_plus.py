import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from test_wo1c_live import Bus
from wo1c_live import Monitor, read
from wo1c_plus import READS, CLASSES, HISTORY, decode, fresh, discovery
from optoberry import database
from cycles import summarize, report


class Synthetic(Bus):
    frame=b'test'
    def _exchange(self,op,k,n,payload):
        if k not in READS:
            return super()._exchange(op,k,n,payload)
        assert op==1 and not payload and n==READS[k][0]
        self.calls.append(k)
        if k=='1185':
            return bytes.fromhex('00000100f40100000000')
        return bytes(n)


class Extended(unittest.TestCase):
    def test_round(self):
        db=database(':memory:')
        self.addCleanup(db.close)
        with TemporaryDirectory() as d:
            path=Path(d)/'state.json'
            m=Monitor(path,extended=True,db=db)
            bus=Synthetic()
            for t in range(1000,1200):
                with patch('wo1c_live.time.time',return_value=t):
                    m.tick(bus,{k:dict(utc=t) for k in ('0480','16A4')},t)
            data=read(t,path)
            self.assertEqual(len(data['extra']),14)
            self.assertEqual(data['extra']['acs'][1],50)
            self.assertEqual(data['week'],['00'*24]*7)
            self.assertEqual(bus.calls.count('1180'),bus.calls.count('1800'))
            for k in CLASSES:
                self.assertEqual(bus.calls.count(k),1)
            self.assertEqual({r[0] for r in db.execute('SELECT DISTINCT address FROM samples')},set(HISTORY))
            self.assertEqual(report(db,t)['coverage'],0)

    def test_guard(self):
        self.assertEqual(decode('160D',bytes.fromhex('ecff00')),{'160D':-2})
        self.assertIsNone(decode('B434',bytes([5,0,1]))['B434'])
        self.assertRaises(ValueError,decode,'1620',bytes(1))
        self.assertFalse(fresh({'03C1':[1,2],'1620':[1,32767],'1180':[1,255],
                                '160D':[2,10],'B404':[800,20]},500))
        self.assertEqual(len({c['unique_id'] for c in discovery().values()}),14)

    def test_gaps(self):
        rows=[(i,t,v,'ok') for i,(t,v) in enumerate([(0,0),(5,1),(15,0),(20,1),(45,0),(50,1)])]
        self.assertEqual(summarize(rows,0,100),dict(starts=3,complete=1,seconds=10,mean=10,coverage=25,end=100))
