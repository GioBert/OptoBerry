import unittest

from mqtt_examples import channels, discovery
from panel_demo import samples
from publisher import render
from wo1c_live import day_attributes


class ReleaseTests(unittest.TestCase):
    def test_project_links(self):
        from html.parser import HTMLParser
        from pathlib import Path

        class Header(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []

            def handle_starttag(self, tag, attrs):
                values = dict(attrs)
                if tag == "a" and "brand" in values.get("class", "").split():
                    self.links.append(values)

        for page in ("index", "energy", "configuration"):
            with self.subTest(page=page):
                header = Header()
                path = Path(__file__).resolve().parents[1] / "panel" / (page + ".html")
                header.feed(path.read_text(encoding="utf-8"))
                link, = header.links
                self.assertEqual(link["href"], "https://github.com/GioBert/OptoBerry")
                self.assertEqual(link["target"], "_blank")
                self.assertTrue({"noopener", "noreferrer"} <= set(link["rel"].split()))
                self.assertIn("GitHub", link["aria-label"])

    def test_discovery(self):
        base, full = discovery(), discovery(True)
        self.assertEqual((len(base), len(full)), (23, 47))
        self.assertEqual(full | base, full)
        from wo1c_discovery import plant_discovery
        self.assertEqual({k: full[k] for k in plant_discovery()}, plant_discovery())
        self.assertFalse(base.keys() & plant_discovery().keys())
        for key in ('unique_id', 'default_entity_id'):
            self.assertEqual(len({d[key] for d in full.values()}), 47)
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
