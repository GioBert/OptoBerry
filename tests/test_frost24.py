import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import json
from frost24 import Campaign, LIMIT, SIZES


class Bus:
    ready = True
    frame = b'frame'
    def __init__(self):
        self.calls = []
    def _exchange(self, op, key, size, payload):
        assert op == 1 and not payload and size == SIZES[key]
        self.calls.append(key)
        return bytes(size)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.flag = self.base/'until'
        self.flag.write_text(str(1000+LIMIT))
        self.now = 1000
        for name in ('time','monotonic'):
            obj = patch('frost24.time.'+name, side_effect=lambda:self.now)
            obj.start()
            self.addCleanup(obj.stop)
        self.c = Campaign(self.base,self.flag)
        self.bus = Bus()

    def tick(self, ts, lag=0):
        self.now = ts
        latest = {k:dict(value=0,utc=ts-lag,quality='ok') for k in ('0480','16A4','04C6','0494')}
        self.c.tick(self.bus,latest,self.now)

    def test_reads(self):
        for i in range(120):
            self.tick(1000+i)
        self.assertEqual(self.bus.calls[:2],['130B','B446'])
        self.assertEqual(set(self.bus.calls),set(SIZES))
        self.assertEqual(self.bus.calls.count('130B'),10)
        rows=[json.loads(line) for line in self.c.path.read_text().splitlines()]
        self.assertEqual(len(rows),len(self.bus.calls))
        self.assertIn('context',rows[0])

    def test_stale_and_stop(self):
        self.tick(1001,16)
        self.assertFalse(self.bus.calls)
        self.tick(1003)
        self.c.stop()
        self.assertTrue(Campaign(self.base,self.flag).off)
        self.tick(1004)
        self.assertEqual(self.bus.calls,['130B'])

    def test_expiry(self):
        self.tick(1000+LIMIT)
        self.assertTrue(self.c.off)
        self.assertFalse(self.bus.calls)

    def test_invalid_window(self):
        self.flag.write_text(str(1001+LIMIT))
        self.assertTrue(Campaign(self.base,self.flag).off)

    def test_manual_stop(self):
        self.flag.unlink()
        self.tick(1001)
        self.assertTrue(self.c.off)
        self.assertFalse(self.bus.calls)

    def test_monotonic(self):
        self.c.deadline=1002
        self.tick(1002)
        self.assertTrue(self.c.off)
        self.assertFalse(self.bus.calls)

    def test_cap(self):
        with patch('frost24.MAX_BYTES',1):
            self.tick(1000)
            self.tick(1001)
            self.assertTrue(self.c.off)
            self.assertEqual(self.bus.calls,['130B'])
