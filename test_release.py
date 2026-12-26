import unittest

from mqtt_examples import channels, discovery
from panel_demo import samples
from publisher import render
from wo1c_live import day_attributes


class ReleaseTests(unittest.TestCase):
    def test_discovery(self):
        base, full = discovery(), discovery(True)
        self.assertEqual((len(base), len(full)), (23, 44))
        for key in ('unique_id', 'default_entity_id'):
            self.assertEqual(len({d[key] for d in full.values()}), 44)
        now = 1760000000
        rows = {k: dict(utc=t, value=v, unit=u, raw=raw)
                for k, (t, v, u, _, raw) in samples(now).items()}
        state = render(rows, channels(), now)
        self.assertEqual(set(state), {v[0] for v in channels().values()})
        for d in full.values():
            self.assertEqual(d['state_topic'], 'optoberry/v1/state')
            self.assertNotIn('command_topic', d)

    def test_exact_day_only(self):
        raw = '00c003000002000002' + '000000' * 5
        self.assertEqual(day_attributes(raw), dict(raw=raw, provisional=['00:00-24:00 [3]'], unresolved=[]))
        for other in ('00c002' + raw[6:], raw[:-2] + '02', raw[6:] + '000000'):
            self.assertTrue(day_attributes(other)['unresolved'])
        for bad in (raw[2:], raw + '00', None, 'z' * 48):
            with self.assertRaises(ValueError):
                day_attributes(bad)
