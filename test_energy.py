import sqlite3
import unittest
from aiohttp.test_utils import AioHTTPTestCase
from diagnostics import create
from energy import analyze, report, KEYS


def generate(states):
    for timestamp, mode, power in states:
        for key, value in zip(KEYS, [int(mode!='off'), power, 45, 0, 0, 50, 37, 4, int(mode=='water')]):
            yield timestamp, key, value


class EnergyTests(unittest.TestCase):
    def test_changeover(self):
        r=analyze(generate([(0,'heat',500),(10,'heat',500),(20,'water',1000),
                            (30,'water',2600),(40,'off',0)]),0,100)
        self.assertEqual(r['complete'],1)
        self.assertEqual(r['totals']['heat'],10)
        self.assertEqual(r['cycles'][0]['wh'],5)
        self.assertEqual(r['totals']['covered'],40)
        self.assertEqual(r['totals']['water'],10)

    def test_partial(self):
        r=analyze(generate([(0,'water',900),(10,'water',None),(40,'water',500),(50,'off',0)]),0,100)
        self.assertEqual(r['complete'],0)
        self.assertEqual(r['count'],2)
        self.assertEqual(r['totals']['covered'],20)
        self.assertNotIn('waterMeasured',r['totals'])

    def test_invalid_state(self):
        rows=list(generate([(0,'off',0),(10,'water',800),(20,'water',810)]))
        rows.append((30,'0494',2))
        r=analyze(rows,0,100)
        self.assertEqual(r['complete'],0)
        self.assertEqual(r['totals']['water'],10)

    def test_cooling(self):
        rows=list(generate([(i,'off',0) for i in range(0,1810,10)]))
        r=analyze(rows,0,2000)
        self.assertEqual(r['cooling']['windows'],1)
        self.assertEqual(r['cooling']['typical'],0)
        self.assertIsNone(analyze([row for row in rows if row[0]!=900],0,2000)['cooling'])

    def test_clock(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript('CREATE TABLE samples(seq integer primary key,utc,address,value,quality);CREATE INDEX sample_time ON samples(utc);')
        self.assertFalse(report(db,6,21600)['points'])
        db.executemany("insert into samples(utc,address,value,quality) values(?,?,?,'ok')",
                       generate([(10,'off',0),(30,'water',2000),(20,'water',1500)]))
        db.execute('pragma query_only=ON')
        data=report(db,6,21600)
        self.assertTrue(data['clock'])
        self.assertEqual(data['complete'],0)
        self.assertRaises(ValueError, report, db, 48, 21600)


class Api(AioHTTPTestCase):
    async def get_application(self):
        return create(True)

    async def test_report(self):
        data=await (await self.client.get('/energy.json?hours=6')).json()
        self.assertTrue(data['demo'])
        self.assertEqual(data['complete'],1)
        self.assertEqual((await self.client.get('/energy.json?hours=48')).status,400)
        self.assertEqual((await self.client.get('/energy.json?key=6000')).status,400)
        self.assertEqual((await self.client.get('/energy.json',headers={'Sec-Fetch-Site':'cross-site'})).status,403)
        self.assertEqual((await self.client.post('/energy.json')).status,405)
        self.assertEqual((await self.client.get('/energy')).status,200)
