"""Synthetic equipment profile and rollback checks."""
import json
from pathlib import Path
import tempfile
import unittest

from aiohttp.test_utils import TestClient, TestServer

from diagnostics import create
from equipment import inventory


class Equipment(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'equipment.json'
        self.data = json.loads((Path(__file__).resolve().parents[1] /
                                'examples/equipment.json').read_text('utf8'))
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.data), encoding='utf8')

    def test_strict_schema(self):
        self.assertEqual(inventory(self.path), self.data['items'])
        item = self.data['items'][0]
        for extra in ({'url': 'https://example.org'}, {'keys': ['../file']},
                      {'notes': ['a'] * 9}, {'label': 'a|b|c'}, {'model': 'a\nb'},
                      {'keys': ['010D', '010D']}, {'keys': ['outdoor']}):
            self.data['items'][0] = dict(item, **extra)
            self.save()
            with self.assertRaises(ValueError):
                inventory(self.path)
        self.path.write_bytes(b' ' * 32769)
        with self.assertRaises(ValueError):
            inventory(self.path)

    async def test_migrate_disable_restore(self):
        before = self.path.read_bytes()
        for demo, path, present in [(False, None, False), (False, self.path, True),
                                    (True, self.path, False), (False, None, False),
                                    (False, self.path, True)]:
            app = create(demo=demo, equipment_file=path)
            async with TestClient(TestServer(app)) as client:
                r = await client.get('/equipment.json')
                self.assertEqual(await r.json(), self.data['items'] if present else [])
                self.assertIn('no-store', r.headers['Cache-Control'])
                for route in ['/', '/configuration', '/energy']:
                    r = await client.get(route)
                    self.assertEqual(r.status, 200)
                    self.assertNotIn('Example T', await r.text())
                self.assertEqual((await client.get('/equipment.json', headers={
                    'Sec-Fetch-Site': 'cross-site'})).status, 403)
                self.assertEqual((await client.post('/equipment.json')).status, 405)
                self.assertEqual((await client.get('/equipment.py')).status, 404)
            self.assertEqual(self.path.read_bytes(), before)
