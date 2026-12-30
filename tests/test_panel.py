import sqlite3
import unittest
from aiohttp.test_utils import AioHTTPTestCase
from diagnostics import create
from history import query
from protocol import PLAN


class DisplayTests(unittest.TestCase):
    def test_reference_is_optional_and_allowlisted(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from diagnostics import display_reference
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'reference.json'
            self.assertIsNone(display_reference(path))
            data = dict(day='2025-01-06', curve=[22,30,37,43,46], slope=.9,
                        offset=0, room=21, private='ignored', quiet=[[0,480,1]])
            path.write_text(json.dumps(data))
            result = display_reference(path)
            self.assertNotIn('private', result)
            self.assertEqual(result['quiet'], [[0,480,1]])
            for patch in [dict(day='?'), dict(quiet=[[480,0,1]]),
                          dict(curve=[1]), dict(offset=float('nan'))]:
                path.write_text(json.dumps(data | patch))
                self.assertIsNone(display_reference(path))


class ChartTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute('create table samples(seq integer primary key, utc, address, value, quality)')
        self.db.executemany("insert into samples(utc,address,value,quality) values(?,'0105',?,'ok')",
                            [(n,n) for n in range(3600)])

    def test_bins(self):
        points = query(self.db, '0105', 1, 3600)['points']
        self.assertLessEqual(len(points), 480)
        self.assertEqual(points[0], (0,0,9,4.5,10))

    def test_rollback(self):
        self.db.execute("insert into samples values(4001,18,'0105',99,'ok')")
        self.assertTrue(query(self.db, '0105', 1, 3600)['uncertain'])


class SocketTests(unittest.IsolatedAsyncioTestCase):
    async def test_busy(self):
        from unittest.mock import patch
        from diagnostics import fetch
        with patch('diagnostics.exchange', side_effect=[ConnectionResetError(), BrokenPipeError(), {}]) as worker:
            self.assertEqual(await fetch(('cycles',24)),{})
            self.assertEqual(worker.await_count,3)
        with patch('diagnostics.exchange', side_effect=ValueError()) as worker:
            with self.assertRaises(ValueError):
                await fetch(('cycles',24))
            self.assertEqual(worker.await_count,1)


class LiveRoutes(AioHTTPTestCase):
    async def get_application(self):
        return create(False)

    async def test_no_display_simulator_in_live_mode(self):
        for asset in ('display.js', 'display.css'):
            self.assertEqual((await self.client.get('/'+asset)).status, 404)


class PanelTests(AioHTTPTestCase):
    async def test_browser_icons(self):
        for page in ('/', '/configuration', '/energy'):
            html = await (await self.client.get(page)).text()
            for name in ('mark.svg', 'favicon.ico', 'apple-touch-icon.png'):
                self.assertIn('href="/' + name + '?v=1"', html)
        for name, signature in [('favicon.ico', bytes.fromhex('000001000300')),
                                ('apple-touch-icon.png', bytes.fromhex('89504e470d0a1a0a'))]:
            response = await self.client.get('/' + name + '?v=1')
            self.assertEqual(response.status, 200)
            body = await response.read()
            self.assertTrue(body.startswith(signature))
            if name.endswith('.png'):
                self.assertEqual(body[16:24], (180).to_bytes(4, 'big') * 2)
        self.assertEqual((await self.client.get('/mark.svg/test')).status, 404)

    async def test_demo_assets_and_profile_isolation(self):
        from unittest.mock import patch
        for asset in ('display.js', 'display.css'):
            response = await self.client.get('/'+asset)
            self.assertEqual(response.status, 200)
            self.assertGreater(len(await response.read()), 100)
        with patch('survey.catalog', side_effect=AssertionError('site data in demo')):
            response = await self.client.get('/settings.json')
            self.assertEqual(response.status, 200)
            self.assertTrue((await response.json())['demo'])

    async def get_application(self):
        return create(True)


    async def test_configuration(self):
        r = await self.client.get('/settings.json')
        data = await r.json()
        self.assertTrue(data['demo'])
        self.assertIs(data['liveDisplay'], False)
        self.assertEqual(data['version'],'0.5.2')
        from diagnostics import display_reference, ROOT
        example = ROOT.parent / 'examples' / 'display-reference.example.json'
        self.assertEqual(data['display'], display_reference(example))
        self.assertEqual(len(data['display']['curve']), 5)
        self.assertEqual(len([v for v in data['catalog'].values() if v.get('program')]),56)
        self.assertEqual(len(data['circulation']['week']),7)
        self.assertNotEqual(data['archive'][0]['2000'], data['archive'][1]['2000'])
        self.assertEqual((await self.client.post('/settings.json')).status, 405)
        self.assertEqual((await self.client.get('/configuration')).status, 200)
        self.assertEqual((await self.client.get('/settings.json', headers={'Sec-Fetch-Site':'cross-site'})).status,403)

    async def test_stream(self):
        r = await self.client.get('/events')
        import json
        data = json.loads((await r.content.readline())[6:])
        self.assertTrue(data['demo'])
        self.assertEqual(set(data['full']),set(PLAN))
        self.assertEqual(len(data['wo1c']['week']),7)
        self.assertEqual(data['wo1c']['room'],21)
        r.close()

    async def test_api(self):
        for path, code in [('/history?hours=1&key=0106',200),('/history?hours=1&key=0710',400),
                           ('/history?hours=2&key=0106',400),('/history?hours=1&key=F010',400),
                           ('/diagnostics.py',404),('/control',404)]:
            self.assertEqual((await self.client.get(path)).status, code)
        self.assertEqual((await self.client.post('/events')).status,405)
        self.assertEqual((await self.client.get('/', headers={'Host':'example.org'})).status,403)

    async def test_external_navigation(self):
        headers = {'Sec-Fetch-Site': 'cross-site', 'Sec-Fetch-Mode': 'navigate',
                   'Sec-Fetch-Dest': 'document', 'Sec-Fetch-User': '?1'}
        self.assertEqual((await self.client.get('/open')).status, 403)
        page = await self.client.get('/open', headers=headers)
        self.assertEqual(page.status, 200)
        self.assertEqual(await page.read(), await (await self.client.get('/')).read())
        self.assertIn("frame-ancestors 'none'", page.headers['Content-Security-Policy'])
        for path in ('/', '/events', '/history', '/panel.js', '/open?x=1', '/control'):
            self.assertEqual((await self.client.get(path, headers=headers)).status, 403)
        for key, value in [('Sec-Fetch-Dest', 'iframe'), ('Sec-Fetch-Mode', 'cors'),
                           ('Sec-Fetch-User', '?0'), ('Origin', 'https://other.invalid'),
                           ('Host', 'other.invalid')]:
            blocked = await self.client.get('/open', headers={**headers, key: value})
            self.assertEqual(blocked.status, 403)
        for key in ('Sec-Fetch-User', 'Sec-Fetch-Dest', 'Sec-Fetch-Mode'):
            missing = {k: v for k, v in headers.items() if k != key}
            self.assertEqual((await self.client.get('/open', headers=missing)).status, 403)
        self.assertEqual((await self.client.post('/open', headers=headers)).status, 403)


class ObservationTests(unittest.TestCase):
    def test_partial_and_invalid_observations(self):
        import json
        import tempfile
        from pathlib import Path
        from diagnostics import display_observations
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'observations.json'
            self.assertIsNone(display_observations(path))
            row = [52, -1.5, 0, 0, 0, 0, 0]
            data = dict(day='2025-01-01', weeks=[row], other='hidden',
                        settings=dict(unit='F', circuit='<tag>', control='above', note='hidden'))
            path.write_text(json.dumps(data))
            self.assertEqual(display_observations(path), dict(day=data['day'], weeks=[row],
                             settings=dict(unit='F', control='above')))
            for rows in ([row, row], [[0]+row[1:]], [row[:-1]], [[True]+row[1:]],
                         [row[:1]+[float('nan')]+row[2:]], [row[:-1]+[170]]):
                path.write_text(json.dumps(dict(data, weeks=rows)))
                self.assertNotIn('weeks', display_observations(path))
            for invalid in ('{}', 'null', '[]', 'x'*33000, '{"day":"2025-02-29"}'):
                path.write_text(invalid)
                self.assertIsNone(display_observations(path))


class LiveDisplayTests(AioHTTPTestCase):
    async def get_application(self):
        return create(live_display=True)

    async def test_opt_in_only_uses_panel_data(self):
        from unittest.mock import patch
        for suffix in ('js', 'css'):
            path = '/display.' + suffix
            self.assertEqual((await self.client.get(path)).status, 200)
            self.assertEqual((await self.client.post(path)).status, 405)
        with patch('survey.catalog', return_value={}), patch('wo1c_live.read', return_value={}), \
                patch('wo1c_live.demo', side_effect=AssertionError('demo leak')):
            payload = await (await self.client.get('/settings.json')).json()
            self.assertIs(payload['liveDisplay'], True)
            self.assertIs(payload['demo'], False)


class DisplayIsolationTests(AioHTTPTestCase):
    async def get_application(self):
        return create(False)

    async def test_disabled_and_demo_do_not_read_private_log(self):
        from unittest.mock import patch
        from diagnostics import Panel
        import json
        with patch('diagnostics.display_observations', side_effect=AssertionError('private read')), \
                patch('survey.catalog', return_value={}), patch('wo1c_live.read', return_value={}):
            self.assertIsNone(json.loads((await Panel().configuration(None)).body)['observations'])
            demo = json.loads((await Panel(True, live_display=True).configuration(None)).body)
            self.assertEqual(len(demo['observations']['weeks']), 52)

    async def test_preview_assets_are_not_served_outside_demo(self):
        for suffix in ('js', 'css'):
            self.assertEqual((await self.client.get('/display.' + suffix)).status, 404)


class DisplayPreviewTests(AioHTTPTestCase):
    async def get_application(self):
        return create(True)

    async def test_demo_assets_and_periods(self):
        for suffix in ('js', 'css'):
            path = '/display.' + suffix
            self.assertEqual((await self.client.get(path)).status, 200)
            self.assertEqual((await self.client.post(path)).status, 405)
        data = await (await self.client.get('/settings.json')).json()
        week = [data['archive'][0][f'{0x9200 + i * 8:04X}'][1] for i in range(7)]
        self.assertNotEqual(week[0], week[-1])
        for raw in week:
            self.assertEqual(len(bytes.fromhex(raw)), 24)
            self.assertEqual(raw[4:18:6], '000')
            self.assertEqual(raw[5:18:6], '211')
