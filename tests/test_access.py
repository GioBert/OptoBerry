"""Isolated session and recovery tests. No production credentials."""
import tempfile
from pathlib import Path
import sys
import unittest
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from server import Access, COOKIE


class Sessions(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.gate = Access(['panel.test', 'other.test'], b'example', b'', Path(tmp.name)/'password')
        self.password = 'a synthetic passphrase'
        self.gate.change(self.password.encode())
        self.client = TestClient(TestServer(self.gate.app()))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def request(self, path, data=None, token='', host='panel.test', origin='https://panel.test'):
        headers = {'Host': host, 'Origin': origin, 'Cookie': COOKIE + '=' + token}
        return await self.client.request('GET' if data is None else 'POST', '/auth/'+path,
                                         data=data, headers=headers, allow_redirects=False)

    async def login(self, password, remember=False):
        data = dict(username='example', password=password)
        if remember:
            data['remember'] = 'on'
        return await self.request('login', data)

    async def test_logout(self):
        r = await self.login(self.password, True)
        self.assertEqual(r.status, 303)
        cookie = r.cookies[COOKIE]
        self.assertTrue(cookie['secure'] and cookie['httponly'])
        self.assertEqual(int(cookie['max-age']), 604800)
        token = cookie.value
        self.assertEqual((await self.request('status', token=token, host='other.test')).status, 401)
        self.assertEqual((await self.request('logout', {'a':'b'}, token, origin='https://other.test')).status, 403)
        self.assertEqual((await self.request('status', token=token)).status, 204)
        self.assertEqual((await self.request('logout', {'a':'b'}, token)).status, 204)
        self.assertEqual((await self.request('status', token=token)).status, 401)

    async def test_reset(self):
        token = (await self.login(self.password)).cookies[COOKIE].value
        new = 'another synthetic passphrase'
        form = dict(code=self.gate.issue(), password=new, confirm=new)
        self.gate.deadline = 0
        self.assertEqual((await self.request('reset', form)).status, 400)
        form['code'] = self.gate.issue()
        self.assertEqual((await self.request('reset', dict(form, confirm='x'))).status, 400)
        self.assertEqual((await self.request('reset', form)).status, 303)
        self.assertEqual((await self.request('reset', form)).status, 400)
        self.assertEqual((await self.request('status', token=token)).status, 401)
        self.assertEqual((await self.login(self.password)).status, 401)
        self.assertEqual((await self.login(new)).status, 303)

    async def test_limits(self):
        for i in range(8):
            self.assertEqual((await self.request('reset', {'code':'bad'})).status, 400)
        self.assertEqual((await self.login(self.password)).status, 429)
