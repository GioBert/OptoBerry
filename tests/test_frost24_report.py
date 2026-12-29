import json
import tempfile
import unittest
from pathlib import Path
from frost24_report import summarize
from protocol import packet


class Report(unittest.TestCase):
    def test_pairs(self):
        def row(t,k,v):
            raw=bytes([v])
            frame=b'\x06'+packet(bytes([1,1])+bytes.fromhex(k)+bytes([1])+raw)
            return json.dumps(dict(ts=t,address=k,raw=raw.hex(),frame=frame.hex()))
        records=[row(t,k,v) for t,k,v in [
            (100,'130B',5),(101,'B446',0),(114,'130B',6),(115,'B446',1),
            (126,'130B',6),(127,'B446',1),(139,'130B',6),(146,'B446',1),
            (151,'130B',2),(152,'B446',0),(201,'130B',6),(202,'B446',1)]]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.jsonl'
            path.write_text('\n'.join(records+['{']))
            x=summarize(path,300,301)
            self.assertEqual(x['invalid'],1)
            self.assertEqual(x['pair_skew_over_5s'],1)
            self.assertEqual(x['repeated_concordance'],1)
            self.assertEqual(x['gaps_over_30s'],1)
            self.assertEqual(x['pairs']['6/1'],3)
            self.assertEqual(len(x['episodes']),2)
            self.assertTrue(x['expired'])
