"""Private recovery worker. The only listener is a local Unix socket."""
import asyncio
import contextlib
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import tempfile
import time
from types import SimpleNamespace
from aiohttp import web
import backup as b
from backup import require

ROOT = Path('/var/lib/optoberry-recovery')
SOCKET = '/run/optoberry-recovery/api.sock'
MAX = 1024**3
CHUNK = 768 * 1024


def profile():
    return b.identity(b.load(b.ETC/b.PROFILE))


def atomic(path, data, private=False):
    f = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if getattr(os, 'getuid', lambda: -1)() == 0:
            import pwd
            uid = pwd.getpwnam('optoberry')
            if path.parent == b.STATE:
                os.chown(f.name, uid.pw_uid, uid.pw_gid)
            elif not private:
                os.chown(f.name, 0, uid.pw_gid)
                os.chmod(f.name, 0o640)
        os.replace(f.name, path)
        if os.name == 'posix':
            fd = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        Path(f.name).unlink(missing_ok=True)


def rename(names):
    current = profile()
    new = b.identity(dict(current, names=names))
    atomic(b.ETC/b.PROFILE, b.encode(new), True)
    return dict(names=new['names'])


def install_system(stage):
    require(b.read_only_defaults())
    # No live MQTT material, command policies or credentials may be installed.
    keys = sorted(b.SETTINGS | {b.PROFILE, 'panel-profile.json',
                                'channels.json.pending', 'mqtt.env.pending'})
    saved = ROOT/('previous-' + secrets.token_hex(10))
    saved.mkdir(mode=0o700)
    for k in keys:
        src = b.ETC/k
        require(not src.is_symlink())
        if src.exists():
            shutil.copy2(src, saved/k)

    def publish(source, rollback=False):
        for k in keys:
            dest = b.ETC/k
            if (source/k).exists():
                atomic(dest, (source/k).read_bytes(), k == b.PROFILE or k.endswith('.pending'))
            elif rollback or k in b.SETTINGS:
                dest.unlink(missing_ok=True)
        if b.ETC == Path('/etc/optoberry'):
            subprocess.run(['systemctl', 'try-restart', 'optoberry-panel.service'],
                           timeout=18, check=True)

    try:
        publish(stage)
    except Exception:
        publish(saved, True)
        raise


def merge_diagnostics(db, apply):
    if apply:
        b.messages.install(db)
    tables={r[0] for r in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
    runs=batches=high=0
    for row in db.execute('SELECT * FROM incoming.message_runs_v1 ORDER BY source,first_seq'):
        source,first,last,start,end,*identity=row
        high=max(high,last)
        prior=None
        if 'message_runs_v1' in tables:
            prior=db.execute("""SELECT * FROM main.message_runs_v1 WHERE source=? AND first_seq<=?
                                ORDER BY first_seq DESC LIMIT 1""",(source,last)).fetchone()
        if prior and prior[2]>=first:
            if (prior[1]!=first or prior[3]!=start or list(prior[5:])!=identity
                    or (prior[2]==last and prior[4]!=end)
                    or (prior[2]-last)*(prior[4]-end)<0):
                raise Conflict()
            if prior[2]>=last:
                continue
            if apply:
                db.execute("""UPDATE main.message_runs_v1 SET last_seq=?,last_utc=?
                               WHERE source=? AND first_seq=?""",(last,end,source,first))
        elif apply:
            db.execute('INSERT INTO main.message_runs_v1 VALUES(?,?,?,?,?,?,?,?,?,?)',row)
        runs+=1
    for row in db.execute('SELECT * FROM incoming.message_display_v1'):
        prior=None
        if 'message_display_v1' in tables:
            prior=db.execute('SELECT * FROM main.message_display_v1 WHERE evidence=?',(row[0],)).fetchone()
        if prior:
            if prior!=row:
                raise Conflict()
            continue
        if apply:
            db.execute('INSERT INTO main.message_display_v1 VALUES(?,?,?)',row)
        batches+=1
    if apply:
        b.advance_sequence(db,high)
    return dict(runs=runs,batches=batches)


def merge(stage, apply=False):
    live = b.STATE/'data.sqlite'
    require(live.is_file() and not live.is_symlink())
    prior = b.STATE/'restored-surveys.json'
    surveys = b.load(prior) if prior.exists() else []
    combined = list(surveys)
    for name in ('restored-surveys.json', 'surveys.json'):
        if (stage/name).exists():
            for record in b.load(stage/name):
                if record not in combined:
                    combined.append(record)
    require(b.read_only_defaults())
    require(len(combined) <= 30 and len(b.encode(combined)) <= b.LIMIT)
    with contextlib.closing(sqlite3.connect(live.as_uri()+('?mode=rw' if apply else '?mode=ro'), uri=True,
                                           timeout=10, isolation_level=None)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('ATTACH DATABASE ? AS incoming',
                   ((stage/'data.sqlite').as_uri()+'?immutable=1',))
        high = db.execute('SELECT max(seq) FROM incoming.samples').fetchone()[0] or 0
        # The reader is append-only between hourly prunes. Detect overlap
        # without holding a write lock for the entire scan.
        same = ' AND '.join('a.'+c+' IS s.'+c for c in
                            'utc local_time address raw value unit quality frame'.split())
        conflict = 'SELECT 1 FROM incoming.samples a JOIN main.samples s USING(seq) WHERE NOT ('+same+') LIMIT 1'
        initial_min = db.execute('SELECT min(seq) FROM main.samples').fetchone()
        last = db.execute('SELECT max(seq) FROM main.samples').fetchone()[0] or 0
        # One consistent scan for missing rows and mismatched overlaps.
        join = ' FROM incoming.samples a LEFT JOIN main.samples s USING(seq)'
        missing = 'SELECT a.*'+join+' WHERE s.seq IS NULL'
        added, mismatched = db.execute(
            'SELECT count(*) FILTER (WHERE s.seq IS NULL), '
            'count(*) FILTER (WHERE s.seq IS NOT NULL AND NOT ('+same+'))'+join
        ).fetchone()
        if mismatched:
            raise Conflict()
        if apply:
            # Pruning or a second writer must not change the previewed set.
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT min(seq) FROM main.samples').fetchone() != initial_min:
                raise Conflict()
            # Only the collector can add rows while the preview is open.
            # Abort if a sequence could have been reused during this scan.
            if high > last and db.execute('SELECT max(seq) FROM main.samples').fetchone()[0] != (last or None):
                if db.execute(conflict).fetchone():
                    raise Conflict()
            details=merge_diagnostics(db,True)
            if added:
                db.execute('INSERT INTO main.samples '+missing)
                added = db.execute('SELECT changes()').fetchone()[0]
            if high:
                db.execute('INSERT OR IGNORE INTO main.restored VALUES (?)', (high,))
            try:
                if combined != surveys:
                    atomic(prior, b.encode(combined), True)
                db.commit()
            except Exception:
                if combined != surveys:
                    atomic(prior, b.encode(surveys), True)
                raise
        else:
            details=merge_diagnostics(db,False)
    return dict(added=added, surveys=len(combined), **details)


class Conflict(Exception):
    pass


def private_key(key):
    require(isinstance(key, str) and len(key) <= 800)
    lines = [s for s in key.splitlines() if s and not s.startswith('#')]
    require(len(lines) == 1 and re.fullmatch('AGE-SECRET-KEY-1[A-Z0-9]{58}', lines[0]))
    return (lines[0]+'\n').encode('ascii')


def inspect_archive(folder, kind, key):
    stage = folder/'verified'
    stage.mkdir(mode=0o700)
    with tempfile.TemporaryFile(dir='/run/optoberry-recovery' if ROOT == Path('/var/lib/optoberry-recovery') else None) as secret:
        secret.write(private_key(key))
        secret.seek(0)
        fd = secret.fileno()
        with (folder/'data.age').open('rb') as src, subprocess.Popen(
            ['/usr/bin/age', '-d', '-i', '/proc/self/fd/'+str(fd)],
            pass_fds=(fd,), stdin=src, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL) as proc:
            with proc.stdout:
                meta, count = b.read_archive(
                    proc.stdout, stage, kind, lambda: reserve(folder))
            require(proc.wait() == 0)
    if meta['id'] != profile()['id']:
        raise Conflict()
    result = dict(kind=kind, created=meta['created'], rows=count)
    if kind == 'history':
        result.update(merge(stage))
    else:
        require(b.read_only_defaults())
        result.update(names=meta['names'])
    return result


def reserve(folder):
    require(shutil.disk_usage(folder).free >= 128*1024**2)


def make_archive(folder, kind, public):
    require(isinstance(public, str) and re.fullmatch('age1[a-z0-9]{58}', public))
    dest = folder/'data.age'
    key = folder/'recipient'
    key.write_text(public)
    def check(size):
        require(size <= MAX)
        reserve(folder)
    b.export(SimpleNamespace(archive=dest, key=key, kind=kind), check)
    require(dest.stat().st_size <= MAX)
    return dict(size=dest.stat().st_size)


class Worker:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.owner = self.job = self.task = None
        self.until = 0

    def clear(self):
        if self.job:
            try:
                shutil.rmtree(self.folder)
            except OSError:
                logging.error('Recovery temporary directory cleanup failed')
                raise
        self.job = self.owner = self.task = None

    def busy(self):
        return self.task and not self.task.done()

    async def expire(self, app):
        async def watch():
            while True:
                await asyncio.sleep(30)
                async with self.lock:
                    if not self.busy() and time.monotonic() > self.until:
                        try:
                            self.clear()
                        except OSError:
                            continue  # Retry cleanup on the next tick.
        timer = asyncio.create_task(watch())
        yield
        timer.cancel()

    def start(self, action, fn, *args):
        self.action = action
        async def do():
            try:
                result = await asyncio.to_thread(fn, *args)
                return dict(done=True, **(result or {}))
            except Conflict:
                return dict(error='conflict')
            except Exception:
                return dict(error='invalid')
            finally:
                self.until = time.monotonic()+1200
        self.task = asyncio.create_task(do())
        return dict(job=self.job)

    async def handle(self, request):
        try:
            async with self.lock:
                action = request.match_info['action']
                owner = request.headers['X-Owner']
                require(len(owner) == 64)
                if action == 'chunk':
                    data = await request.read()
                    args = request.headers
                else:
                    args = await request.json()
                    require(isinstance(args, dict))
                result = self.dispatch(action, owner, args, data if action == 'chunk' else None)
                if isinstance(result, web.StreamResponse):
                    return result
                return web.json_response(result)
        except Exception:
            return web.json_response(dict(error='invalid'), status=400)

    def dispatch(self, action, owner, args, data=None):
        if action == 'profile':
            return dict(names=profile()['names'])
        if action == 'key':
            return dict(key=subprocess.check_output(['/usr/bin/age-keygen'],
                            stderr=subprocess.DEVNULL, timeout=5).decode())
        if action == 'rename':
            require(not self.busy())
            return rename(args['names'])
        if action in ('export', 'upload'):
            if self.busy():
                return dict(error='busy')
            if self.job and self.owner != owner and time.monotonic() < self.until:
                return dict(error='busy')
            kind = args['kind']
            require(kind in ('history','system'))
            if action == 'upload':
                require(type(args['size']) is int and 0 < args['size'] <= MAX)
            else:
                require(isinstance(args['public'], str) and re.fullmatch('age1[a-z0-9]{58}', args['public']))
            if shutil.disk_usage(ROOT).free < (3600 if kind == 'history' else 1200)*1024**2:
                return dict(error='space')
            self.clear()
            self.kind = kind
            self.folder = Path(tempfile.mkdtemp(dir=ROOT, prefix='job-'))
            self.job = secrets.token_urlsafe(24)
            self.owner = owner
            self.until = time.monotonic()+1200
            if action == 'export':
                return self.start(action, make_archive, self.folder, self.kind, args['public'])
            self.expected = args['size']
            self.action = 'upload'
            return dict(job=self.job)
        require(self.job and self.owner == owner and args['job'] == self.job)
        require(self.busy() or time.monotonic() < self.until)
        self.until = time.monotonic()+1200
        path = self.folder/'data.age'
        if action == 'chunk':
            require(self.action == 'upload' and 0 < len(data) <= CHUNK)
            reserve(self.folder)
            with path.open('ab') as out:
                require(out.tell() == int(args['offset']) and out.tell()+len(data) <= self.expected)
                out.write(data)
            return {}
        if action == 'inspect':
            require(self.action == 'upload' and path.stat().st_size == self.expected)
            self.preview_profile = profile()
            return self.start(action, inspect_archive, self.folder, self.kind, args['key'])
        if action == 'cancel':
            require(not self.busy())
            self.clear()
            return {}
        if action == 'status':
            return dict(done=False) if self.busy() else self.task.result()
        require(not self.busy() and self.task.result().get('done'))
        if action == 'download' and self.action == 'export':
            return web.FileResponse(path)
        if action == 'apply' and self.action == 'inspect':
            require(b.read_only_defaults())
            if self.preview_profile != profile():
                return dict(error='conflict')
            stage = self.folder/'verified'
            if self.kind == 'system':
                require(b.load(stage/b.PROFILE)['id'] == profile()['id'])
                return self.start(action, install_system, stage)
            return self.start(action, merge, stage, True)
        raise ValueError()


def app():
    worker = Worker()
    api = web.Application(client_max_size=CHUNK+1)
    api.router.add_post('/{action}', worker.handle)
    api.cleanup_ctx.append(worker.expire)
    return api


if __name__ == '__main__':
    os.umask(0o077)
    for path in ROOT.glob('job-*'):
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
    async def serve():
        runner = web.AppRunner(app(), access_log=None)
        await runner.setup()
        site = web.UnixSite(runner, SOCKET)
        await site.start()
        # Minimal DietPi images may lack nss-systemd. RuntimeDirectory is
        # provisioned by PID 1 and owned by the active gateway's dynamic UID.
        gateway = Path('/run/optoberry-access')
        info = gateway.lstat()
        require(gateway.is_dir() and not gateway.is_symlink() and info.st_uid != 0
                and info.st_mode & 0o777 == 0o700)
        os.chmod(SOCKET, 0o600)
        os.chown(SOCKET, info.st_uid, -1)
        await asyncio.Event().wait()
    asyncio.run(serve())
