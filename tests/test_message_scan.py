import json
import unittest
from unittest.mock import Mock, patch

from message_log import SOURCES, display_history
from message_scan import Scanner, RECHECK
from optoberry import database
from protocol import Controller, packet
from test_message_log import frame


class Scans(unittest.TestCase):
    def setUp(self):
        self.db = database(':memory:')
        self.addCleanup(self.db.close)
        self.scan = Scanner(self.db)
        self.latest = {k:dict(raw='00') for k in SOURCES}
        self.bus = Mock(ready=True,last=0)
        self.values = [(30-i,i%2) for i in range(30)]
        self.bus.history_slot.side_effect = lambda i: frame(i,*self.values[i])
        self.now = 10

    def steps(self,n):
        for _ in range(n):
            self.scan.tick(self.bus,self.latest,self.now,self.now+1)
            self.now += 1

    def batches(self):
        return [json.loads(row[0]) for row in self.db.execute(
            'SELECT entries FROM message_display_v1 ORDER BY rowid')]

    def test_wire_and_timeout(self):
        port = Mock(timeout=4,write_timeout=2)
        reader = Controller(port)
        with self.assertRaises(ValueError):
            reader.history_slot(0)
        reader.ready = True
        for bad in (-1,30,False):
            with self.assertRaises(ValueError):
                reader.history_slot(bad)
        port.write.assert_not_called()
        for i in range(30):
            port.read.return_value = frame(i)
            self.assertEqual(reader.history_slot(i),frame(i))
            self.assertEqual(port.write.call_args_list[-2].args[0],
                             packet(bytes.fromhex('0007a80109')+bytes([i])))
            self.assertEqual(port.write.call_args.args[0],bytes([6]))
        for bad in (b'',frame(1),frame(0)[:-1]):
            port.read.return_value = bad
            with self.assertRaises(ValueError):
                reader.history_slot(0)
            self.assertEqual((port.timeout,port.write_timeout),(4,2))

    def test_idle_only(self):
        self.scan.tick(self.bus,self.latest,1,1.7)
        self.scan.tick(self.bus,{},1,2)
        self.bus.last = 9.9
        self.steps(1)
        self.bus.ready = False
        self.steps(1)
        self.bus.history_slot.assert_not_called()

    def test_probe_and_full(self):
        self.steps(35)
        self.assertEqual([a.args[0] for a in self.bus.history_slot.call_args_list],
                         list(range(30))+list(RECHECK))
        self.assertEqual(len(display_history(self.db)),15)
        self.now += 31
        self.steps(5)
        self.assertEqual(self.bus.history_slot.call_count,39)
        self.values[10] = (20,1)
        self.now += 301
        self.steps(35)
        self.assertEqual(len(self.batches()),2)
        self.scan = Scanner(self.db)
        self.steps(35)
        self.assertEqual(len(self.batches()),2)
        self.latest['0710']['raw'] = '01'
        self.steps(35)
        self.assertEqual(len(self.batches()),2)
        self.assertEqual(self.bus.history_slot.call_count,144)

    def test_burst_and_rotation(self):
        self.steps(35)
        first = self.batches()[0]
        self.values = [(31,i%2) for i in range(14)] + self.values[:16]
        self.now += 32
        self.steps(35)
        events = display_history(self.db)
        self.assertEqual(len(events),15)
        self.assertEqual(sum(r['minutes']==0 for r in events),7)
        self.values = [(80-i,i%2) for i in range(30)]
        self.now += 32
        with self.assertLogs(level='WARNING'):
            self.steps(35)
        self.assertEqual(len(self.batches()),3)
        self.assertEqual(first,self.batches()[0])

    def test_torn_scan_and_stop(self):
        self.steps(34)
        self.values[0] = (31,0)
        self.steps(1)
        self.assertIsNone(display_history(self.db))
        self.assertTrue(self.batches()[0]['partial'])
        self.now += 3
        self.steps(34)
        self.assertEqual(len(display_history(self.db)),15)
        self.now += 301
        self.steps(8)
        self.scan.interrupt()
        self.assertEqual(len(self.batches()[-1]['frames']),8)
        self.assertEqual(len(display_history(self.db)),15)

    def test_clock_jump(self):
        self.steps(3)
        with patch('message_scan.time.time',return_value=1):
            self.steps(1)
        self.assertTrue(self.batches()[0]['partial'])
        self.assertIsNone(display_history(self.db))
