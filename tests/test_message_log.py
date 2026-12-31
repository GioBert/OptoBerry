import unittest
import sqlite3
import tempfile
from pathlib import Path
from alerts import current, describe, timeline
from optoberry import database, prune
from message_log import archive, captured_slot, changes, confirmed_episodes, record, stamp
from protocol import packet


def frame(slot, minute=0, flag=1):
    raw = bytes([slot]) + (1800000000+60*minute).to_bytes(4,'little') + bytes([44,flag,3,0])
    return bytes([6])+packet(bytes.fromhex('0107a80109')+raw)


class Evidence(unittest.TestCase):
    def setUp(self):
        self.db = database(':memory:')
        self.addCleanup(self.db.close)

    def put(self, ts, value, source='0700', quality='raw'):
        raw = (int(value)<<44).to_bytes(32,'little') if isinstance(value,int) else value
        seq = self.db.execute('INSERT INTO samples(utc,address,raw,quality) VALUES(?,?,?,?)',
                              (ts,source,raw,quality)).lastrowid
        record(self.db,source,seq,ts,raw,quality)
        return seq

    def test_intervals(self):
        for i,b in enumerate([0,1,1,0,1,0]):
            self.put(100+30*i,b)
        events=timeline(self.db,260)['events']
        self.assertEqual([(e['start'],e['last'],e['end']) for e in events],[(220,220,250),(130,160,190)])
        self.assertEqual(events[1]['before'],100)
        self.assertNotEqual(describe(('0704',44))['it'],events[0]['it'])

    def test_markers_are_not_clearances(self):
        for i in range(10):
            self.put(100+30*i, i not in (0,9))
            raw=bytes.fromhex('2c2028041203'+('1300' if i<2 else '1301' if i<6 else '1303')+'00')
            self.put(101+30*i,raw,'0710')
        result=timeline(self.db,376)
        self.assertEqual(len(result['events']),1)
        self.assertEqual(len(result['events'][0]['markers']),2)
        self.assertEqual(len(result['stored']),3)
        self.assertIsNone(result['native'])
        self.assertIsNone(stamp(bytes.fromhex('2c2028023103120000')))
        self.assertIsNone(stamp(bytes(9)))

    def test_clock_gaps_and_invalid(self):
        for t in (100,130,115,200):
            self.put(t,1)
        self.put(230,b'bad')
        self.put(260,0)
        data=timeline(self.db,265)
        self.assertTrue(data['clock'] and data['gaps'])
        self.assertEqual(len(data['events']),3)
        self.assertTrue(all(e['partial'] and e['end'] is None for e in data['events']))

    def test_durable(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.sqlite'
            self.db=database(path)
            seq=self.put(40,1)
            self.db.commit()
            self.db.close()
            self.db=database(path)
            try:
                record(self.db,'0700',seq,40,bytes(32),'raw')
                self.put(70,1)
                self.put(100,0)
                prune(self.db,900000)
                self.assertEqual(self.db.execute('select count(*) from samples').fetchone()[0],0)
                rows=archive(self.db)['runs']
                self.assertEqual([(r['start'],r['last']) for r in rows],[(100,100),(40,70)])
            finally:
                self.db.close()

    def test_native(self):
        rows=[dict(id=i,source='general',code='2C',wall='2028-04-12T13:%02d'%minute,
                   state='start' if i%2==0 else 'end') for i,minute in enumerate([3,5,6,11])]
        self.assertEqual([x['minutes'] for x in confirmed_episodes(rows+rows)],[2,5])
        self.assertIsNone(confirmed_episodes(rows[1:])[0]['start'])
        self.assertIsNone(confirmed_episodes(rows[:1])[0]['end'])
        with self.assertRaises(ValueError):
            confirmed_episodes([rows[0],dict(rows[0],state='end')])

    def test_rotation(self):
        def batch(i):
            return [captured_slot(frame(k,i-k)) for k in range(30)]
        first=batch(40)
        self.assertEqual(changes(None,first)[0],'initial')
        self.assertEqual(changes(first,first),('unchanged',[]))
        self.assertEqual(len(changes(first,batch(42))[1]),2)
        self.assertEqual(changes(first,batch(80))[0],'uncertain')
        self.assertIsNone(first[0]['state'])
        with self.assertRaises(ValueError):
            changes(first,first[:-1])
        for bad in [frame(30),frame(1)[:-1],frame(1)[:-1]+b'X']:
            with self.assertRaises(ValueError):
                captured_slot(bad)

    def test_compatibility(self):
        rows={k:dict(utc=5,raw=(1<<44).to_bytes(32,'little').hex()) for k in ('0700','0704','0708')}
        self.assertEqual(current(rows,6)['count'],3)
        self.assertNotIn('signals',current(rows,6))
        self.assertEqual(len(current(rows,6,details=True)['signals']),3)
        self.assertIsNone(current(rows,80)['active'])

    def test_snapshot_scope(self):
        from message_log import verified_snapshot
        data=dict(revision='204d041a0000044e',frames=[
            [100+i,frame(i,0,i%2).hex()] for i in range(30)])
        events=confirmed_episodes(verified_snapshot(data))
        self.assertEqual(len(events),15)
        self.assertEqual(events[0]['minutes'],0)
        self.assertEqual(events[-1]['end']['id'],1)
        for offset, value in ((13,45),(14,2),(15,4)):
            raw=bytearray(frame(0))
            raw[offset]=value
            raw[-1]=sum(raw[2:-1])%256
            data['frames'][0][1]=raw.hex()
            self.assertEqual(verified_snapshot(data)[-1]['state'],'gap')

    def test_verified_display(self):
        from message_log import display_batch,display_history
        rows=[dict(id=4-i,source='WO1C',code='2C',wall='2028-04-12T13:%02d'%minute,
                   state='start' if i%2==0 else 'end') for i,minute in enumerate([3,5,6,11])]
        self.assertTrue(display_batch(self.db,'test',12345,rows))
        self.assertFalse(display_batch(self.db,'test',12345,rows))
        self.assertEqual([x['minutes'] for x in timeline(self.db,12500)['native']],[2,5])
        with self.assertRaises(ValueError):
            display_batch(self.db,'test',12345,rows[1:])
        display_batch(self.db,'other',12346,[rows[0],rows[-1]])
        self.assertEqual([x['minutes'] for x in display_history(self.db)],[None,None])
        display_batch(self.db,'clock',12347,[rows[0],dict(rows[1],wall='2028-04-12T13:02')])
        self.assertEqual([x['minutes'] for x in display_history(self.db)],[None,None])

    def test_future_and_missed_sample(self):
        for t,b in [(100,1),(200,1),(120,0),(150,1),(210,0)]:
            self.put(t,b)
        data=timeline(self.db,180)
        self.assertTrue(data['clock'])
        self.assertTrue(all(e['end'] is None for e in data['events']))
        self.assertTrue(all(e['end'] is None for e in timeline(self.db,220)['events']))

    def test_invalid_breaks_contact(self):
        self.put(100,1)
        self.put(130,0,quality='unknown')
        self.put(160,0)
        self.assertIsNone(timeline(self.db,165)['events'][0]['end'])
