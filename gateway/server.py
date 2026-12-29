"""HTTPS gateway with optional private profile and recovery service."""
import asyncio
import ctypes
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import socket
import sys
import tempfile
import time

from aiohttp import web, ClientSession, DummyCookieJar, ClientTimeout, ClientError
from yarl import URL

ROOT = Path(__file__).resolve().parent
SOCKET = '/run/optoberry-access/admin.sock'
RECOVERY = '/run/optoberry-recovery/api.sock'
COOKIE = '__Host-optoberry'
PAGES = ('/', '/energy', '/configuration', '/open')
ASSETS = ('/auth/style.css', '/auth/access.js')
UPSTREAM = URL('http://127.0.0.1:8787')


def derive(password, salt):
    return hashlib.scrypt(password, salt=salt, n=32768, r=8, p=3, maxmem=67108864)


def initial_check(password, stored):
    # libcrypt uses a static buffer. Only call under the login lock.
    crypt = ctypes.CDLL('libcrypt.so.1').crypt
    crypt.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    crypt.restype = ctypes.c_char_p
    return stored.startswith(b'$6$') and hmac.compare_digest(crypt(password, stored) or b'', stored)


class Access:
    def __init__(self, hosts, user, initial, state):
        self.hosts, self.user, self.initial, self.state = hosts, user, initial, state
        self.sessions = {}
        self.lock = asyncio.Lock()
        self.failures = []
        self.code, self.deadline = b'', 0

    def issue(self):
        code = secrets.token_urlsafe(24)
        self.code = hashlib.sha256(code.encode()).digest()
        self.deadline = time.monotonic() + 600
        return code

    async def admin(self, reader, writer):
        try:
            writer.write(self.issue().encode() + b'\n')
            await writer.drain()
        finally:
            writer.close()

    def verify(self, password):
        try:
            data = self.state.read_bytes()
        except FileNotFoundError:
            return initial_check(password, self.initial)
        return len(data) == 80 and hmac.compare_digest(derive(password, data[:16]), data[16:])

    def change(self, password):
        salt = secrets.token_bytes(16)
        data = salt + derive(password, salt)
        with tempfile.NamedTemporaryFile(dir=self.state.parent, delete=False) as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, self.state)

    def valid(self, key):
        return self.sessions.get(key, 0) > time.monotonic()

    def page(self, req, error='', status=200):
        reset = req.path == '/auth/reset'
        dest = req.query.get('next', '/')
        if dest not in PAGES or dest == '/open':
            dest = '/'
        template = (ROOT / 'login.html').read_text(encoding='utf8')
        html = (template.replace('@mode', 'reset' if reset else 'login')
                .replace('@next', dest).replace('@message', error))
        return web.Response(text=html, status=status, content_type='text/html')

    async def submit(self, req, key):
        if (req.headers.get('Origin') != 'https://' + req.host
                or req.content_type != 'application/x-www-form-urlencoded'):
            raise web.HTTPForbidden()
        if req.path == '/auth/logout':
            self.sessions.pop(key, None)
            resp = web.Response(status=204)
            resp.set_cookie(COOKIE, '', max_age=0, secure=True, httponly=True, samesite='Lax')
            return resp
        if req.path not in ('/auth/login', '/auth/reset'):
            raise web.HTTPForbidden()
        if not 0 < (req.content_length or 0) <= 8192:
            raise web.HTTPBadRequest()
        form = await req.post()
        password = form.get('password', '').encode()
        reset = req.path == '/auth/reset'
        async with self.lock:
            now = time.monotonic()
            self.failures = [t for t in self.failures if now-t < 60]
            if len(self.failures) >= 8:
                return self.page(req, 'wait', 429)
            self.failures.append(now)
            if not password or b'\0' in password or len(password) > 1024:
                return self.page(req, 'invalid', 400)
            if reset:
                if len(form['password']) < 15 or form.get('confirm') != form['password']:
                    return self.page(req, 'match', 400)
                digest = hashlib.sha256(form.get('code', '').strip().encode()).digest()
                if now >= self.deadline or not hmac.compare_digest(self.code, digest):
                    return self.page(req, 'expired', 400)
                self.code = b''
                try:
                    await asyncio.to_thread(self.change, password)
                finally:
                    self.sessions.clear()
                self.failures.pop()
                raise web.HTTPSeeOther('/auth/login?changed=1')
            ok = await asyncio.to_thread(self.verify, password)
            if not ok or form.get('username', '').encode() != self.user:
                return self.page(req, 'invalid', 401)
            self.failures.pop()
            self.sessions.pop(key, None)
            self.sessions = {k:v for k,v in self.sessions.items() if v > now}
            if len(self.sessions) >= 128:
                del self.sessions[next(iter(self.sessions))]
            remember = form.get('remember') == 'on'
            ttl = 7*86400 if remember else 43200
            token = secrets.token_urlsafe(32)
            self.sessions[req.host, token] = now + ttl
            dest = req.query.get('next')
            resp = web.HTTPSeeOther(dest if dest in PAGES[:3] else '/')
            resp.set_cookie(COOKIE, token, max_age=ttl if remember else None,
                            secure=True, httponly=True, samesite='Lax')
            raise resp

    async def recovery(self, req, key):
        import json
        from aiohttp import UnixConnector
        if not self.valid(key):
            raise web.HTTPUnauthorized()
        if (req.method != 'POST' or req.headers.get('Origin') != 'https://' + req.host
                or req.headers.get('X-OptoBerry') != '1'):
            raise web.HTTPForbidden()
        action = req.path.split('/')[-1]
        if action not in ('profile','rename','key','export','upload','chunk','inspect',
                           'status','download','apply','cancel'):
            raise web.HTTPNotFound()
        headers = {'X-Owner': hashlib.sha256(key[1].encode()).hexdigest()}
        if action == 'chunk':
            if req.content_type != 'application/octet-stream' or not 0 < (req.content_length or 0) <= 786432:
                raise web.HTTPBadRequest()
            payload = await req.read()
            headers.update(job=req.headers.get('X-Job',''), offset=req.headers.get('X-Offset',''))
        else:
            if req.content_type != 'application/json' or not 0 < (req.content_length or 0) <= 8192:
                raise web.HTTPBadRequest()
            try:
                args = await req.json()
            except ValueError:
                raise web.HTTPBadRequest() from None
            if not isinstance(args, dict):
                raise web.HTTPBadRequest()
            if action in ('rename','export','upload','apply'):
                async with self.lock:
                    now = time.monotonic()
                    self.failures = [t for t in self.failures if now-t < 60]
                    if len(self.failures) >= 8:
                        raise web.HTTPTooManyRequests()
                    password = args.pop('password', '')
                    if not (isinstance(password, str) and 0 < len(password) <= 1024
                            and '\0' not in password and await asyncio.to_thread(self.verify, password.encode())):
                        self.failures.append(now)
                        raise web.HTTPForbidden()
            payload = json.dumps(args).encode()
            headers['Content-Type'] = 'application/json'
        if not self.valid(key):
            raise web.HTTPUnauthorized()
        try:
            async with ClientSession(connector=UnixConnector(path=RECOVERY),
                    timeout=ClientTimeout(total=None, sock_read=30)) as client:
                async with client.post('http://localhost/'+action, data=payload,
                                       headers=headers, allow_redirects=False) as r:
                    if not self.valid(key):
                        raise web.HTTPUnauthorized()
                    if action == 'download' and r.status == 200:
                        out = web.StreamResponse(headers={'Content-Type':'application/octet-stream',
                                                         'Content-Length':str(r.content_length)})
                        await out.prepare(req)
                        async for part in r.content.iter_chunked(131072):
                            if not self.valid(key):
                                break
                            await out.write(part)
                        return out
                    return web.Response(status=r.status, body=await r.read(), content_type='application/json')
        except (ClientError, TimeoutError):
            raise web.HTTPServiceUnavailable() from None

    async def handle(self, req):
        if req.host not in self.hosts:
            raise web.HTTPForbidden()
        key = (req.host, req.cookies.get(COOKIE))
        if req.path.startswith('/recovery/'):
            return await self.recovery(req, key)
        if req.method == 'POST':
            return await self.submit(req, key)
        if req.method not in ('GET', 'HEAD'):
            raise web.HTTPForbidden()
        if req.path in ASSETS:
            return web.FileResponse(ROOT / req.path.split('/')[-1])
        if req.path in ('/auth/login', '/auth/reset'):
            return self.page(req)
        if not self.valid(key):
            if req.path in PAGES:
                raise web.HTTPSeeOther('/auth/login?next=' + req.path)
            raise web.HTTPUnauthorized()
        if req.path == '/auth/status':
            return web.Response(status=204)
        try:
            return await self.proxy(req, key)
        except (ClientError, TimeoutError):
            raise web.HTTPBadGateway() from None

    async def proxy(self, req, key):
        url = UPSTREAM.with_path(req.path).with_query(req.query)
        headers = {k:v for k,v in req.headers.items() if k.lower().startswith('sec-fetch-')}
        async with self.client.request(req.method, url, headers=headers, allow_redirects=False) as r:
            out = web.StreamResponse(status=r.status, headers={'Content-Type': r.headers.get(
                'Content-Type', 'application/octet-stream')})
            if r.content_type == 'text/event-stream':
                await out.prepare(req)
                async for data in r.content.iter_any():
                    if not self.valid(key):
                        break
                    await out.write(data)
                return out
            data = await r.read()
            if not self.valid(key):
                raise web.HTTPUnauthorized()
            if r.content_type == 'text/html' and r.status == 200:
                data = data.replace(b'</head>', b'<script defer src="/auth/access.js"></script></head>', 1)
            return web.Response(status=r.status, headers=out.headers, body=data)

    async def connect(self, app):
        async with ClientSession(cookie_jar=DummyCookieJar(),
                                 timeout=ClientTimeout(total=None, sock_connect=4, sock_read=35)) as client:
            self.client = client
            yield

    def app(self):
        app = web.Application(client_max_size=786433)
        app.cleanup_ctx.append(self.connect)
        app.on_response_prepare.append(secure)
        app.router.add_route('*', '/{path:.*}', self.handle)
        return app


async def secure(req, resp):
    action = "'self'" if req.path in ('/auth/login', '/auth/reset') else "'none'"
    resp.headers.update({'Cache-Control': 'no-store', 'Referrer-Policy': 'same-origin',
                         'X-Content-Type-Options': 'nosniff',
                         'Content-Security-Policy': "default-src 'self'; frame-ancestors 'none'; "
                         "base-uri 'none'; object-src 'none'; form-action " + action})


async def start():
    user, initial = (Path(os.environ['CREDENTIALS_DIRECTORY']) / 'reader').read_bytes().strip().split(b':', 1)
    gate = Access(os.environ['PANEL_HOSTS'].split(), user, initial,
                  Path(os.environ['STATE_DIRECTORY']) / 'password')
    app = gate.app()
    async def console(app):
        async with await asyncio.start_unix_server(gate.admin, SOCKET):
            yield
    app.cleanup_ctx.append(console)
    return app


if __name__ == '__main__':
    if sys.argv[1:] == ['issue-code']:
        if not sys.stdout.isatty() or os.geteuid() != 0:
            sys.exit('Use an administrator terminal')
        with socket.socket(socket.AF_UNIX) as sock:
            sock.connect(SOCKET)
            print(sock.makefile().readline().strip())
    else:
        web.run_app(start(), host='127.0.0.1', port=18878, access_log=None, shutdown_timeout=3)
