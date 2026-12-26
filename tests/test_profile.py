from pathlib import Path
import json
import unittest
from unittest.mock import patch
import tempfile
import survey
from test_survey import Reader


class ProfileTests(unittest.TestCase):
    def test_revision(self):
        class Different(Reader):
            def _exchange(self, op, k, n, data):
                if k != '00F8' or op!=1 or data:
                    raise AssertionError('unexpected request')
                return bytes(8)

        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            runtime=root/'run'
            runtime.mkdir()
            with patch.object(survey,'catalog',return_value={'9200':{'size':24}}):
                s=survey.Survey(root,runtime)
                s.tick(Different(),{},100)
                self.assertFalse(s.archive)
                self.assertFalse(s.pending)
                self.assertEqual(json.loads(s.public.read_bytes()),[])

    def test_public_catalog(self):
        entries=json.loads(survey.CORE.read_bytes())
        self.assertEqual(len(entries),12)
        for v in entries.values():
            self.assertEqual(len(v['help'].split('|')),2)
            self.assertTrue(v['primary'])
