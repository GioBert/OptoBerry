from unittest import TestCase
from publisher import plant_signals
from wo1c_live import validated
from wo1c_discovery import plant_discovery, discovery


class Continuity(TestCase):
    def test_partial_cache(self):
        data = dict(at=200, room=19, confirmed={'flow':[100,30]}, delta=3)
        result = validated(data,220,mqtt=True)
        self.assertEqual(result['flow_info'],dict(confirmed_at=100,age_s=120,reused=True))
        self.assertFalse(result['room_info']['reused'])
        self.assertNotIn('delta',result)
        self.assertNotIn('flow',validated(data,221,mqtt=True))
        self.assertNotIn('flow',validated(data,210))
        self.assertNotIn('flow',validated(data,99,mqtt=True))

    def test_states(self):
        rows = {k:dict(value=1,utc=100,quality='ok') for k in ('048D','04C6','0480')}
        self.assertTrue(all(plant_signals(rows,101).values()))
        rows['0480']['value']=0
        self.assertFalse(plant_signals(rows,101)['possibile_sbrinamento'])
        self.assertIsNone(plant_signals(rows,121)['possibile_sbrinamento'])
        rows['048D']['value']=2
        self.assertIsNone(plant_signals(rows,101)['pompa_cr1'])
        self.assertTrue(all(v is None for v in plant_signals(rows,131).values()))
        self.assertTrue(all(v is None for v in plant_signals({},100).values()))

    def test_discovery(self):
        self.assertEqual(len(plant_discovery()),3)
        for cfg in [*discovery().values(), *plant_discovery().values()]:
            self.assertNotIn('command_topic',cfg)
            self.assertEqual(cfg['expire_after'],45)
            if cfg.get('device_class')=='temperature':
                self.assertIn('_info',cfg['json_attributes_template'])


    def test_survey_does_not_starve_targets(self):
        self.run_scan(False)

    def test_schedule_collection_with_live_targets(self):
        baseline,_,targets,_ = self.run_scan(True,enabled=False)
        for latency in (.10,.32):
            reads,slots,confirmations,batches = self.run_scan(True,latency)
            self.assertEqual([k for k,t in reads],[k for k,t in baseline])
            self.assertLess(max(abs(t-u) for (_,t),(_,u) in zip(reads,baseline)),.01)
            self.assertEqual(len(confirmations),len(targets))
            self.assertLess(slots[0][0],60)
            self.assertGreaterEqual(sum(i==29 for t,i in slots),4)
            self.assertGreaterEqual(batches,1)

    def run_scan(self, extended, latency=.10, enabled=True):
        import survey
        import sys
        import tempfile
        import time
        from pathlib import Path
        from unittest.mock import MagicMock, patch
        import optoberry as ob
        from test_plus import Synthetic

        class Clock:
            now = 0
            def is_set(self):
                return self.now >= (2400 if extended else 290)
            def wait(self, seconds):
                self.now += max(.001, seconds)

        clock = Clock()
        confirmations = []
        preferences = set()

        reads, slots = [], []
        class Reader(Synthetic):
            last = 0
            def history_slot(self,index):
                from test_message_log import frame
                slots.append((clock.now,index))
                clock.now += latency
                self.last = clock.now
                return frame(index,30-index,index%2)

            def start(self):
                pass
            def close(self):
                pass
            def read(self, key):
                clock.now += .20
                self.last = clock.now
                reads.append((key,clock.now))
                if extended and ob.PLAN[key][2]=='C':
                    return bytes.fromhex('c800').ljust(ob.PLAN[key][1], bytes(1))
                return bytes(ob.PLAN[key][1])
            def _exchange(self, op, key, size, payload):
                clock.now += .20
                self.last = clock.now
                if extended and (key in survey.FIELDS or key in scan.extra):
                    assert op==1 and not payload
                    return bytes(size)
                if key in ('7001', 'B200', 'B280'):
                    preferences.add(key)
                    return {'7001': b'\x04', 'B200': bytes(6),
                            'B280': b'\0\0' + 'Office'.encode('utf-16-le').ljust(40, b'\0')}[key]
                if key == '1180':
                    confirmations.append(clock.now)
                return super()._exchange(op, key, size, payload)

        class Scan:
            next = 0
            pending = True
            calls = 0
            def tick(self, *args):
                self.calls += 1
                clock.now += .20
                self.last = clock.now

        scan = Scan()
        if extended:
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            directory = Path(tmp.name)
            (directory/'runtime').mkdir()
            with patch.object(survey, 'SITE', directory/'absent'), patch.object(survey, 'EXTENDED', Path(__file__)):
                scan = survey.Survey(directory, directory/'runtime')
        server = MagicMock()
        server.accept.side_effect = BlockingIOError
        ports = MagicMock()
        device = MagicMock(vid=0x1a86, pid=0x7523, device=ob.os.path.realpath(ob.DEVICE))
        ports.comports.return_value = [device]
        db = ob.database(':memory:')
        self.addCleanup(db.close)
        with (tempfile.TemporaryDirectory() as d,
            patch.dict(sys.modules, {'serial':MagicMock(), 'serial.tools':MagicMock(),
                                    'serial.tools.list_ports':ports}),
            patch.object(ob,'history_retry',0 if enabled else float('inf')),
            patch.object(ob,'STATE',Path(d)), patch.object(ob,'SOCKET',Path(d)/'control'),
            patch.object(ob,'STOP',clock), patch.object(ob,'Controller',return_value=Reader()),
            patch.object(Path,'is_file',lambda path: path.name.endswith('.enabled')),
            patch.object(Path,'exists',lambda path: False),
            patch('survey.Survey',return_value=scan),
            patch('wo1c_live.Monitor.save'),
            patch.object(time,'monotonic',side_effect=lambda:clock.now)
        ):
            ob.session(db,dict(writes_enabled=False,allow=[]),server)
        if extended:
            self.assertEqual(len(scan.archive),1)
            self.assertIn('9428',scan.archive[0])
            self.assertEqual(db.execute('SELECT count(*) FROM commands').fetchone()[0],0)
        else:
            self.assertGreater(scan.calls,100)
        self.assertGreaterEqual(len(confirmations),4)
        self.assertEqual(preferences, {"7001", "B200", "B280"})
        self.assertLess(max(y-x for x,y in zip(confirmations, confirmations[1:])),120)
        return reads,slots,confirmations,db.execute("SELECT count(*) FROM message_display_v1").fetchone()[0]


    def test_conflict_retry(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from test_wo1c_live import Bus
        from wo1c_live import Monitor, read

        class Conflict(Bus):
            def _exchange(self, op, k, n, payload):
                data = super()._exchange(op, k, n, payload)
                if k == '1800' and self.calls.count('1800') == 2:
                    return bytes(2)
                return data

        with TemporaryDirectory() as d:
            path = Path(d)/'state.json'
            monitor = Monitor(path)
            bus = Conflict()
            for now in range(1000,1063):
                with patch('wo1c_live.time.time',return_value=now):
                    monitor.tick(bus,{k:dict(utc=now) for k in ('0480','16A4')},now)
                if now == 1050:
                    data = read(now,path,mqtt=True)
                    self.assertEqual(data['flow_info'],dict(confirmed_at=1001,age_s=49,reused=True))
                    self.assertFalse(data['room_info']['reused'])
                    self.assertNotIn('flow',read(now,path))
            self.assertEqual(bus.calls.count('1800'),3)
            self.assertFalse(read(now,path,mqtt=True)['flow_info']['reused'])
