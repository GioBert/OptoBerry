"""Local read-only telemetry. No serial or broker dependencies."""
import argparse
import asyncio
import json
import time
from pathlib import Path

from aiohttp import web
from protocol import PLAN

MODULE_DIR = Path(__file__).resolve().parent
# The installer places assets beside the modules, the checkout keeps them at the root.
ROOT = (MODULE_DIR.parent if MODULE_DIR.name == "src" else MODULE_DIR) / "panel"
SNAPSHOT = Path("/run/optoberry/latest.json")
SOCKET = "/run/optoberry-history.sock"
FILES = {"alerts.js":"alerts.js", "alerts.css":"alerts.css", "schedule.js":"schedule.js", "energy":"energy.html", "energy.css":"energy.css", "energy.js":"energy.js", "configuration": "configuration.html", "configuration.css": "configuration.css", "configuration.js": "configuration.js", "mark.svg": "mark.svg", "favicon.ico": "favicon.ico", "apple-touch-icon.png": "apple-touch-icon.png", "": "index.html", "panel.css": "panel.css", "panel.js": "panel.js"}


def snapshot():
    try:
        data = json.loads(SNAPSHOT.read_bytes())
        return {k: [r["utc"], r["value"], r["unit"], r["quality"], r["raw"]]
                for k, r in data.items() if k in PLAN}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


async def headers(request, response):
    response.headers.update({
        "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; "
                                   "base-uri 'none'; object-src 'none'; form-action 'none'",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Cache-Control": "no-store",
    })


def explicit_navigation(request):
    """Only serve the static shell on a user-initiated top-level navigation."""
    return (request.method == 'GET' and request.raw_path == '/open'
            and request.headers.get('Sec-Fetch-Mode') == 'navigate'
            and request.headers.get('Sec-Fetch-Dest') == 'document'
            and request.headers.get('Sec-Fetch-User') == '?1')


async def open_panel(request):
    if not explicit_navigation(request):
        raise web.HTTPForbidden()
    return web.FileResponse(ROOT / 'index.html')


@web.middleware
async def local(request, handler):
    host = request.host
    if (host.split(':')[0] not in ('127.0.0.1', 'localhost') or
            (request.headers.get('Sec-Fetch-Site') == 'cross-site' and
             not explicit_navigation(request)) or
            request.headers.get('Origin', 'http://' + host) != 'http://' + host):
        raise web.HTTPForbidden()
    return await handler(request)


async def asset(request):
    name = request.path[1:]
    if name not in FILES:
        raise web.HTTPNotFound()
    return web.FileResponse(ROOT / FILES[name])


def display_reference(path):
    """Only allow dated numeric observations, never arbitrary local file content."""
    from datetime import date
    try:
        data = json.loads(path.read_bytes())
        stamp = date.fromisoformat(data['day']).isoformat()
        curve = data['curve']
        if not isinstance(curve, list) or len(curve) != 5 or not all(
                type(x) is int and 0 <= x <= 100 for x in curve):
            return None
        result = dict(day=stamp, curve=curve)
        for key in ('slope', 'offset', 'room'):
            x = data[key]
            if type(x) not in (int, float) or not -100 <= x <= 100:
                return None
            result[key] = x
        for key in ('buffer', 'quiet', 'electric', 'heating', 'water', 'loop'):
            slots = data.get(key, [])
            if not isinstance(slots, list) or len(slots) > 8:
                return None
            for slot in slots:
                if not (isinstance(slot, list) and len(slot) == 3 and
                        all(type(n) is int for n in slot) and
                        0 <= slot[0] < slot[1] <= 1440 and 1 <= slot[2] <= 3):
                    return None
            result[key] = slots
        return result
    except (OSError, ValueError, KeyError, TypeError):
        return None


def display_observations(path):
    """Validate an optional transcription, independent of telemetry and curve data."""
    from datetime import date
    import re
    try:
        with path.open('rb') as stream:
            raw = stream.read(32769)
        if len(raw) > 32768:
            return None
        data = json.loads(raw)
        day = date.fromisoformat(data['day']).isoformat()
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        return None
    result = dict(day=day)
    rows = data.get('weeks')
    if isinstance(rows, list) and 0 < len(rows) <= 53:
        seen = set()
        for row in rows:
            if not (isinstance(row, list) and len(row) == 7
                    and type(row[0]) is int and 1 <= row[0] <= 53 and row[0] not in seen
                    and all(type(x) in (float, int) and -100 <= x <= 150 for x in row[1:3])
                    and all(type(x) is int and 0 <= x <= 169 for x in row[3:])):
                break
            seen.add(row[0])
        else:
            result['weeks'] = rows
    fields = data.get('settings')
    if isinstance(fields, dict):
        patterns = dict(language='[A-Z]{2}', unit='[CF]', circuit=r'[\w .-]{1,24}',
                        **dict.fromkeys(('contrast', 'control', 'saver'), 'below|middle|above'))
        result['settings'] = {k: fields[k] for k, pattern in patterns.items()
                              if isinstance(fields.get(k), str) and re.fullmatch(pattern, fields[k])}
    return result


class Panel:
    def __init__(self, demo=False, *, live_display=False):
        self.live_display = live_display and not demo
        self.demo = demo
        self.clients = set()
        self.current = {}
        self.last = 0
        self.cache = {}
        self.energy_cache = {}
        self.lock = asyncio.Lock()

    def sample(self):
        now = time.monotonic()
        if now - self.last >= 4 or not self.last:
            if self.demo:
                from panel_demo import samples
                self.current = samples(int(time.time()))
            else:
                self.current = snapshot()
            self.last = now
        return self.current

    async def stream(self, request):
        if len(self.clients) >= 6:
            raise web.HTTPServiceUnavailable()
        response = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
        self.clients.add(response)
        try:
            await response.prepare(request)
            prev = None
            while request.transport and not request.transport.is_closing():
                rows = self.sample()
                data = {"now": int(time.time()), "demo": self.demo}
                from alerts import current
                data['alert'] = current({k:dict(utc=r[0], value=r[1], quality=r[3], raw=r[4])
                                         for k,r in rows.items() if k.startswith('07') or k=='0480'}, data['now'], details=True)
                import wo1c_live
                data['wo1c'] = (wo1c_live.demo(data['now']) if self.demo else
                                 wo1c_live.read(data['now'], preferences=self.live_display))
                if prev is None or prev.keys() != rows.keys():
                    data["periods"] = {k: x[0] for k, x in PLAN.items()}
                    data["full"] = rows
                else:
                    data["set"] = {k: v for k, v in rows.items() if prev[k][1:] != v[1:]}
                    data["times"] = {k: v[0] for k, v in rows.items()
                                     if prev[k][0] != v[0] and k not in data["set"]}
                payload = json.dumps(data, separators=(',', ':'), allow_nan=False)
                await asyncio.wait_for(response.write(f"data: {payload}\n\n".encode()), 4)
                prev = rows
                await asyncio.sleep(5)
        except (ConnectionError, asyncio.TimeoutError):
            pass
        finally:
            self.clients.discard(response)
        return response

    async def configuration(self, request):
        from survey import CORE, catalog, extend
        items = json.loads(CORE.read_bytes()) if self.demo else catalog()
        now = int(time.time())
        if self.demo:
            extend(items)
            recent = {k: [now-120, '00'*v['size']] for k,v in items.items() if 'size' in v}
            recent['2000'][1] = 'd200'
            recent['200E'][1] = 'cc01'
            recent['6007'][1] = '2800'
            recent['600C'][1] = 'c201'
            recent['2007'][1] = '0900'
            recent['2001'][1] = 'b400'
            recent['6000'][1] = 'f401'
            for key, raw in {'7000':'06','B000':'02','B001':'02','B005':'02','7200':'01','7D00':'02','7902':'01',
                             '3000':'c800','3001':'aa00','4000':'be00','4001':'a000'}.items():
                recent[key][1] = raw
            for k, item in items.items():
                if item.get('program'):
                    weekday = item['day'] < 5
                    slots = {'hc':'38a002a0c001003501' if weekday else '40a802a8c001004001',
                             'hc2':'40a002' if weekday else '48a802', 'hc3':'00c002',
                             'dhw':'00c00138a002', 'buffer':'30a001', 'electric':'385001',
                             'vent':'308002', 'cool':'609002'}
                    recent[k][1] = slots[item['program']].ljust(48, '0')
            if '6006' in recent:
                recent['6006'][1] = '2602'
            older = dict(recent, **{'2000': [now-86400, 'b400']})
            archive = [recent, {k: [now-86400, v[1]] for k,v in older.items()}]
        else:
            path = SNAPSHOT.with_name('surveys.json')
            archive = json.loads(path.read_bytes()) if path.exists() else []
        initial = Path('/etc/optoberry/initial.json')
        baseline = json.loads(initial.read_bytes()) if not self.demo and initial.exists() else {}
        import wo1c_live
        state = (wo1c_live.demo if self.demo else wo1c_live.read)(now)
        circulation = {k: state[k] for k in ('week', 'week_at') if k in state}
        reference = (dict(day='2025-01-06', curve=[22, 30, 37, 43, 46], slope=0.9,
                          offset=0, room=21, buffer=[[360, 1200, 1]], quiet=[[0, 360, 1]],
                          electric=[[420, 540, 1]], heating=[[420, 1200, 2]],
                          water=[[420, 1200, 2]], loop=[[0, 1440, 3]])
                     if self.demo else display_reference(initial.with_name('display-reference.json')))
        observations = None
        if self.demo:
            observations = dict(day='2025-01-06',
                                weeks=[[i, i/2-5, i/2-7, 54-i, 0, i%3, 0] for i in range(52,0,-1)],
                                settings=dict(language='EN', unit='C', circuit='HC 1',
                                              contrast='middle', control='above', saver='below'))
        elif self.live_display:
            observations = display_observations(initial.with_name('display-observations.json'))
        return web.json_response(dict(observations=observations, liveDisplay=self.live_display, display=reference, circulation=circulation, model='WO1C 204D', version='0.5.2', demo=self.demo,
                                      catalog=items, archive=archive, baseline=baseline, now=now))

    async def energy(self, request):
        hours = request.query.get('hours','24')
        if hours not in ('6','24') or set(request.query)-{'hours'}:
            raise web.HTTPBadRequest()
        return await self.cached(('energy', int(hours)), self.energy_cache, 300)

    async def history(self, request):
        from history import options
        try:
            args = options(request.query.get('key'), request.query.get('hours'))
        except ValueError:
            raise web.HTTPBadRequest() from None
        return await self.cached(args, self.cache, 25)

    async def cached(self, args, cache, ttl):
        def hit():
            entry = cache.get(args)
            if entry is not None and 0 <= time.monotonic() - entry[0] < ttl:
                return web.Response(body=entry[1], content_type='application/json')

        response = hit()
        if response is not None:
            return response
        # Serialize socket activation only on misses. Another client may
        # already have populated this key by the time the lock is ours.
        async with self.lock:
            response = hit()
            if response is not None:
                return response
            started = time.monotonic()
            energy = args[0] == 'energy'
            try:
                if self.demo:
                    from panel_demo import series
                    from energy import demo
                    now = int(time.time())
                    data = demo(args[1], now) if energy else series(*args, now)
                else:
                    data = await asyncio.wait_for(fetch(args), 13 if energy else 12)
                if energy:
                    data['demo'] = self.demo
                body = json.dumps(data, separators=(',', ':'), allow_nan=False).encode()
            except (OSError, ValueError, asyncio.TimeoutError):
                raise web.HTTPServiceUnavailable() from None
            cache.pop(args, None)
            if len(cache) >= 12:
                cache.pop(next(iter(cache)))
            cache[args] = (started, body)
            return web.Response(body=body, content_type='application/json')


async def fetch(args):
    # The socket may still count a previous short-lived worker during teardown.
    for delay in (0, .15, .4):
        if delay:
            await asyncio.sleep(delay)
        try:
            return await exchange(args)
        except ConnectionError:
            if delay == .4:
                raise


async def exchange(args):
    reader, writer = await asyncio.open_unix_connection(SOCKET, limit=1024*1024)
    try:
        writer.write(json.dumps(args).encode() + b'\n')
        await writer.drain()
        line = await reader.readline()
        if not line:
            raise ConnectionResetError('history socket busy')
        if await reader.read(1):
            raise ValueError('unexpected trailing history data')
        return json.loads(line)
    finally:
        writer.close()
        await writer.wait_closed()


def create(demo=False, *, live_display=False, equipment_file=None):
    from equipment import inventory
    parts = [] if demo else inventory(equipment_file)

    async def equipment(request):
        return web.json_response(parts)

    panel = Panel(demo, live_display=live_display)
    app = web.Application(middlewares=[local], client_max_size=1024)
    app.on_response_prepare.append(headers)
    if demo or panel.live_display:
        async def display_asset(request):
            return web.FileResponse(ROOT / ('display.' + request.match_info['ext']))
        app.router.add_get('/display.{ext:js|css}', display_asset)
    app.router.add_get('/equipment.json', equipment, allow_head=False)
    app.router.add_get('/open', open_panel, allow_head=False)
    app.router.add_get('/settings.json', panel.configuration, allow_head=False)
    app.router.add_get('/events', panel.stream, allow_head=False)
    app.router.add_get('/energy.json', panel.energy, allow_head=False)
    app.router.add_get('/history', panel.history, allow_head=False)
    app.router.add_get('/{name:.*}', asset)
    return app


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--live-display', action='store_true', help='Enable the read-only WO1C display')
    parser.add_argument('--equipment-file', type=Path, help='Private equipment inventory (JSON)')
    parser.add_argument('--installed-profile', action='store_true')
    args = parser.parse_args()
    if args.installed_profile and not args.demo:
        from equipment import panel_profile
        options = panel_profile(Path('/etc/optoberry/panel-profile.json'))
        args.live_display = options['live']
        args.equipment_file = Path('/etc/optoberry/equipment.json') if options['equipment'] else None
    from inspect import signature
    options = {'handler_cancellation': True} if 'handler_cancellation' in signature(web.run_app).parameters else {}
    web.run_app(create(args.demo, live_display=args.live_display, equipment_file=args.equipment_file), host='127.0.0.1', port=8787, access_log=None,
                shutdown_timeout=2, **options)
