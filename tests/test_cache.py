"""Synthetic tests for the bounded read path and its cache."""
import asyncio
import json
import sqlite3
import history
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

import diagnostics as panel


class CachedPanel(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_hits_and_expiry(self):
        p = panel.Panel()
        request = SimpleNamespace(query={'key':'0105','hours':'24'})
        async def sample(args):
            await asyncio.sleep(.01)
            return {'points':[[1,2,3]]}
        with patch.object(panel,'fetch',side_effect=sample) as fetch:
            replies = await asyncio.gather(*(p.history(request) for _ in range(6)))
            self.assertEqual(fetch.await_count,1)
            async with p.lock:
                reply = await asyncio.wait_for(p.history(request),.3)
            self.assertEqual(reply.body,replies[0].body)
            self.assertEqual(reply.content_type,'application/json')
            key = ('0105',24)
            t, data = p.cache[key]
            p.cache[key] = (t-25,data)
            await p.history(request)
            self.assertEqual(fetch.await_count,2)

    def test_clock_crosses_several_bins(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE samples(seq,utc,address,value,quality)')
        db.executemany("INSERT INTO samples VALUES(?,?,'0105',1,'ok')",
                       [(1,2000),(2,4000),(3,0),(4,6000)])
        data = history.query(db,'0105',24,86400)
        self.assertTrue(data['uncertain'])
        self.assertEqual(len(data['points']),1)
        self.assertGreater(data['points'][0][0],4000)

    async def test_energy_and_errors(self):
        p = panel.Panel()
        q = SimpleNamespace(query={})
        with patch.object(panel,'fetch',new=AsyncMock(side_effect=[OSError(), {'ok':1}])) as fetch:
            with self.assertRaises(panel.web.HTTPServiceUnavailable):
                await p.energy(q)
            self.assertFalse(p.energy_cache)
            for _ in range(3):
                response = await p.energy(q)
                self.assertEqual(json.loads(response.body),dict(demo=False,ok=1))
            self.assertEqual(fetch.await_count,2)
