import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from day_balance import compute, daystart
from balance import Balance, MODES
from publisher import attach_balance


def sample(t, valve=1, comp=1, flag=0, flow=38, output=3600, watts=1200):
    return {k:(t,v) for k,v in zip(('0480','0494','04C6','0105','0106','16A0','16A4','16A1'),
                                   (comp,valve,flag,flow,33,output,watts,999999))}


class Ledger(unittest.TestCase):
    def test_partition(self):
        b=Balance()
        for t in range(0,1000,10):
            b.push(t,sample(t, valve=int(t<400), flag=int(t>=800)))
        d=b.summary(1000)
        self.assertEqual((d['dhw_s'],d['heat_s'],d['defrost_s'],d['other_s']),(390,390,190,20))
        self.assertEqual(d['dhw_ratio'],3)
        self.assertEqual(d['heat_ratio'],3)
        self.assertEqual(sum(d[k+'_s'] for k in MODES),990)
        self.assertAlmostEqual(d['electric_kwh'],.33)
        self.assertNotIn('defrost_thermal_kwh',d)

    def test_inversion_and_missing(self):
        b=Balance()
        for t in (0,10,20):
            b.push(t,sample(t,flag=0,flow=28,output=17257))
        b.push(30,sample(30,watts=None))
        b.push(60,sample(60))
        b.push(70,sample(70,flag=None))
        b.push(80,None)
        b.push(90,sample(90))
        d=b.summary(100)
        self.assertEqual(d['other_s'],30)
        self.assertEqual(d['measured_s'],30)
        self.assertIsNone(d['heat_ratio'])
        self.assertIsNone(Balance().summary(100)['electric_kwh'])

    def test_incremental(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript('CREATE TABLE samples(seq integer primary key,utc,address,value,quality);CREATE INDEX sample_time ON samples(utc);')
        a=daystart(1798153500)
        for t in range(a-30,a+810,10):
            db.executemany("insert into samples(utc,address,value,quality) values(?,?,?,'ok')",
                           [(t,k,v) for k,(_,v) in sorted(sample(t).items(),key=lambda x:x[0]=='0494')])
        db.execute('pragma query_only=ON')
        cached=compute(db,a,{})
        for i in range(1,801,47):
            cached=compute(db,a+i,cached)
        cached=compute(db,a+801,cached)
        self.assertEqual(cached,compute(db,a+801,{}))
        self.assertEqual(cached['report']['dhw_s'],800)
        self.assertEqual(cached['report']['off_s'],0)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'t'
            p.write_text(json.dumps(cached))
            msg={'raw':10}
            attach_balance(msg,a+810,p)
            self.assertEqual(msg['balance']['dhw_ratio'],3)
            for now in (a+600,a+980):
                empty={}
                attach_balance(empty,now,p)
                self.assertEqual(empty,{})
            p.write_text('{')
            attach_balance(empty,a+810,p)
            self.assertEqual(empty,{})
