import csv
from pathlib import Path
import tempfile
import unittest
import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('join_export', HERE / 'join_export.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def load(name, key):
    with (HERE / name).open(encoding='utf-8-sig', newline='') as fp:
        rows = list(csv.DictReader(fp, delimiter=';'))
    result = {r[key]: r for r in rows}
    assert len(result) == len(rows)
    return result


class Reference(unittest.TestCase):
    def test_reverse_links(self):
        events = load('events.csv', 'event_id')
        addresses = load('addresses.csv', 'address')
        self.assertEqual((len(events), len(addresses)), (9, 504))
        self.assertEqual(sum(r['observed']=='error' for r in addresses.values()), 0)
        for key, item in events.items():
            for addr in filter(None, item['candidate_addresses'].split('|')):
                if addr not in addresses:
                    self.assertEqual(item['basis'], 'conflict')
                else:
                    self.assertIn(key, addresses[addr]['event_ids'].split('|'))
        for addr, row in addresses.items():
            self.assertRegex(addr, r'^0x[0-9A-F]{4}$')
            for key in filter(None, row['event_ids'].split('|')):
                if not row['slot_index']:
                    self.assertIn(addr, events[key]['candidate_addresses'].split('|'))
        for event in (x for x in events.values() if x['basis'] in ('array','candidate')):
            start = int(event['candidate_addresses'], 16)
            for i in range(56):
                row = addresses[f'0x{start+i:04X}']
                self.assertEqual((row['day_index'], row['slot_index'], row['requested_bytes']),
                                 (str(i//8+1), str(i%8+1), '3'))
                self.assertIn(event['event_id'], row['event_ids'].split('|'))

    def test_evidence(self):
        events = load('events.csv', 'event_id')
        addresses = load('addresses.csv', 'address')
        self.assertEqual({k for k,v in events.items() if v['confidence']=='unique'}, {'7292','7296','7543'})
        for k,r in events.items():
            group = r['matching_bases'].split('|')
            self.assertIn(r['candidate_addresses'],group)
            self.assertEqual(r['basis'],'array' if len(group)==1 else 'candidate')
            for i in range(56):
                row=addresses['0x%04X' % (int(r['candidate_addresses'],16)+i)]
                for field in ('confidence','basis','matching_bases'):
                    self.assertEqual(row[field],r[field])
        obs = load('observations.csv','address')
        self.assertEqual(len(obs),1821)
        self.assertEqual(sum(r['result']=='error' for r in obs.values()),104)
        for key,r in obs.items():
            self.assertRegex(key,r'^0x[0-9A-F]{4}$')
            self.assertEqual(set(r),{'address','operation','requested_bytes','result'})
        self.assertEqual(len(load('registers.csv','address')),66)

    def test_registers_match_reader(self):
        import sys
        sys.path.insert(0,str(HERE.parent / "src"))
        try:
            from protocol import PLAN
            from wo1c_plus import READS
            from wo1c_live import GROUP
        finally:
            sys.path.pop(0)
        rows=load('registers.csv','address')
        expected={k:(n,p) for k,(p,n,_) in PLAN.items()}
        expected.update(READS)
        expected.update({k:(n,45) for k,n in GROUP})
        self.assertEqual(len(expected),len(rows))
        for k,(size,period) in expected.items():
            r=rows['0x'+k]
            self.assertEqual((int(r['bytes']),int(r['interval_s'])),(size,period))
            self.assertTrue(r['it'] and r['en'] and r['conversion'])

    def test_metadata_only(self):
        xml = """<ECNDataSet xmlns="urn:example">
        <ecnDataPoint><Id>5</Id><DataPointTypeId>356</DataPointTypeId></ecnDataPoint>
        <ecnEventLog><DataPointId>5</DataPointId><EventTypeId>123</EventTypeId>
        <EventTypeName>=example</EventTypeName><EventValue_Int>999</EventValue_Int>
        <DeviceName>private</DeviceName></ecnEventLog></ECNDataSet>"""
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'test.xmlv'
            p.write_text(xml, encoding='utf8')
            self.assertEqual(tool.extract(p), [('123', "'=example", '', '')])
            p.write_text(xml.replace('356', '999'), encoding='utf8')
            with self.assertRaises(ValueError):
                tool.extract(p)


if __name__ == '__main__':
    unittest.main()
