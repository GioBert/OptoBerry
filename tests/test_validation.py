import tempfile
import unittest
from pathlib import Path
import time
from validation import Trial, FAST, SLOTS, REVISION, EXTRA
from protocol import packet, parse


class Fake:
    ready = True
    def __init__(self):
        self.calls = []

    def _exchange(self, op, k, n, data):
        assert op == 1 and not data
        self.calls.append(k)
        if k == '00F8':
            return REVISION
        assert (FAST | SLOTS | {k:v[0] for k,v in EXTRA.items()})[k] == n
        self.frame = b'\x06'+packet(bytes([1,1])+bytes.fromhex(k)+bytes([n])+bytes(n))
        return parse(self.frame, op, k, n)


class TestValidation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.flag = self.root/'until'
        self.flag.write_text(str(int(time.time()+600)))
        self.trial = Trial(self.root, self.flag)
        self.bus = Fake()
        self.latest = {k:dict(utc=int(time.time()),value=0) for k in ['0480','16A4']}

    def test_round(self):
        for i in range(115):
            self.trial.tick(self.bus, self.latest, time.monotonic()+i*2)
        self.assertEqual(self.bus.calls[0], '00F8')
        self.assertEqual(set(self.bus.calls[1:]), set(FAST)|set(SLOTS))
        self.assertTrue(all(self.bus.calls.count(k)==1 for k in SLOTS))
        self.assertEqual(len(self.trial.path.read_text().splitlines()),114)

    def test_pause(self):
        self.trial.tick(self.bus, {}, 1)
        self.flag.unlink()
        self.trial.tick(self.bus, self.latest, 5)
        self.assertFalse(self.bus.calls)

    def test_revision(self):
        self.bus._exchange=lambda *args:bytes(8)
        self.trial.tick(self.bus,self.latest,1)
        self.assertTrue(Trial(self.root,self.flag).off)

    def test_expiry(self):
        self.trial.tick(self.bus,self.latest,self.trial.deadline)
        self.assertFalse(self.bus.calls)


    def test_interleave(self):
        flag = self.root/'validation2.enabled'
        flag.touch()
        trial = Trial(self.root, self.flag)
        for i in range(100):
            now = time.monotonic()
            trial.next = 0 if i % 3 == 0 else now+2
            trial.extra_next = 0
            trial.tick(self.bus, self.latest, now)
        self.assertTrue(set(EXTRA).issubset(self.bus.calls))
        self.assertEqual(self.bus.calls.count('1620'), 1)
        self.assertEqual(self.bus.calls[0], '00F8')
        self.assertTrue(trial.path.exists() and trial.extra_path.exists())
        flag.unlink()
        trial.next = time.monotonic()+3
        trial.extra_next = 0
        trial.tick(self.bus, self.latest, time.monotonic())
        self.assertFalse(trial.extra)

    def test_secondary_failure(self):
        (self.root/'validation2.enabled').touch()
        trial = Trial(self.root, self.flag)
        trial.tick(self.bus,self.latest,time.monotonic())
        def fail(*args):
            raise ValueError('bad frame')
        self.bus._exchange = fail
        with self.assertLogs(level='ERROR'):
            trial.tick(self.bus,self.latest,time.monotonic())
        self.assertTrue(trial.extra_failed.exists())
        self.assertFalse(trial.off)

    def test_resume(self):
        self.trial.path.write_text('{"address":"9318"}\n')
        trial = Trial(self.root,self.flag)
        self.assertNotIn('9318', trial.slots)
        self.assertEqual(len(trial.slots), 55)
