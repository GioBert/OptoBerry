import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import survey
from protocol import PLAN


class Reader:
    ready = True

    def _exchange(self, op, k, n, data):
        if op == 1 and k == '00F8' and n == 8 and not data:
            return bytes.fromhex('204d041a0000044e')
        if op != 1 or data or k in PLAN or n not in (1, 2, 24):
            raise AssertionError('unsafe operation')
        return bytes(n)


class SurveyTest(unittest.TestCase):
    def test_collection(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            runtime = root / 'run'
            runtime.mkdir()
            s = survey.Survey(root, runtime)
            now = int(time.time())
            rows = {k: dict(utc=now, raw='00'*PLAN[k][1], quality='ok') for k in s.base}
            s.tick(Reader(), {}, 0)
            self.assertFalse(s.archive)
            for i in range(1, 300):
                s.tick(Reader(), rows, i)
            again = survey.Survey(root, runtime)
            again.tick(Reader(), rows, 400)
            self.assertEqual(len(again.archive), 1)
            self.assertEqual(set(again.archive[0]), s.base | s.extra.keys())
            self.assertEqual(json.loads(s.public.read_bytes()), s.archive)

    def test_reject_override(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'unknown.json'
            path.write_text('{"0000":{"size":2}}')
            with patch.object(survey, 'SITE', path), self.assertRaises(ValueError):
                survey.catalog()


class ScheduleSurvey(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.runtime = self.root/'runtime'
        self.runtime.mkdir()
        self.flag = self.root/'wo1c.enabled'
        self.flag.touch()
        for attr, path in [('SITE', self.root/'absent'), ('EXTENDED', self.flag)]:
            guard = patch.object(survey, attr, path)
            guard.start()
            self.addCleanup(guard.stop)
        self.scan = survey.Survey(self.root, self.runtime)
        self.calls = []
        self.failure = None

    ready = True

    def _exchange(self, op, key, size, data):
        self.assertEqual((op, data), (1, b''))
        self.calls.append((key, size))
        if key == '00F8':
            return bytes.fromhex('204d041a0000044e') if self.failure != 'revision' else bytes(8)
        if size == 3:
            if key == '92AC' and self.failure == 'short':
                return bytes(2)
            return bytes([0, 192, 1]) if int(key, 16) % 8 == 0 else bytes(3)
        return bytes(size)

    def advance(self, ticks):
        for i in range(ticks):
            rows = {k:dict(utc=int(time.time()), quality='ok', raw='00'*PLAN[k][1])
                    for k in self.scan.base}
            before = len(self.calls)
            self.scan.tick(self, rows, i)
            self.assertLessEqual(len(self.calls)-before, 1)

    def test_complete(self):
        import backup
        self.advance(600)
        expected = [(f'{base+i:04X}', 3) for base in
                    (0x9200,0x9238,0x9270,0x92A8,0x92E0,0x9350,0x93C0,0x93F8) for i in range(56)]
        self.assertEqual([x for x in self.calls if x[1]==3], expected)
        self.assertEqual(self.calls[0], ('00F8', 8))
        self.assertEqual(len(self.scan.archive), 1)
        record = self.scan.archive[0]
        backup.survey(record)
        self.assertEqual(record['9428'][1], '00c001'+'00'*21)
        self.assertEqual(survey.catalog()['3000']['unit'], '°C')
        self.assertEqual(json.loads(self.scan.public.read_bytes()), self.scan.archive)
        self.assertEqual(survey.Survey(self.root, self.runtime).archive, self.scan.archive)

    def test_failed_supplement(self):
        self.failure = 'short'
        self.advance(600)
        self.assertEqual(self.calls[-1], ('92AC', 3))
        self.assertEqual(set(self.scan.archive[0]), self.scan.base | self.scan.extra.keys())

    def test_wrong_revision(self):
        self.failure = 'revision'
        self.advance(600)
        self.assertEqual(self.calls, [('00F8', 8)])
        self.assertEqual(self.scan.archive, [])

    def test_no_extension_without_flag(self):
        self.flag.unlink()
        self.assertEqual(survey.catalog(), json.loads(survey.CORE.read_bytes()))
