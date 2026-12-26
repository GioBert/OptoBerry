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
