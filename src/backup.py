"""Local administrator recovery. Never load a supplied database or extract paths."""
import argparse
from contextlib import closing
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import shlex
import sqlite3
import tomllib
import stat
import subprocess
import tempfile
import time
from uuid import UUID, uuid4

import message_log as messages
from protocol import PLAN
from wo1c_plus import HISTORY

ETC = Path('/etc/optoberry')
STATE = Path('/var/lib/optoberry')
PROFILE = 'installation.json'
FLAGS = {'wo1c.enabled', 'survey.enabled', 'display-preferences.enabled'}
SETTINGS = FLAGS | {'equipment.json', 'initial.json', 'display-reference.json',
                    'display-observations.json'}
READ_ONLY = dict(writes_enabled=False, allow=[])
OPTIONS = {'config.toml', 'panel-profile.json', 'mqtt.env.pending', 'channels.json.pending'}
LIMIT = 4 * 1024 * 1024
MAX_ROWS = 5_000_000


def require(condition):
    if not condition:
        raise ValueError('invalid recovery input')


def identity(data):
    require(isinstance(data, dict) and set(data) == {'id', 'names'}
            and isinstance(data['id'], str) and str(UUID(data['id'])) == data['id']
            and UUID(data['id']).version == 4)
    names = data['names']
    require(isinstance(names, list) and len(names) == 2)
    for name in names:
        require(isinstance(name, str) and name.isprintable() and 0 < len(name) <= 64
                and name == name.strip())
    return data


def header(data):
    require(data['format'] == 'optoberry' and type(data['version']) is int)
    data = data.copy()
    if data['version'] == 1:
        require('names' not in data)
        data.update(version=2, names=[data.pop('home'), data.pop('plant')])
    require(data['version'] in ((2, 3, 4) if data['kind']=='history' else (2, 3)) and data['kind'] in ('system', 'history'))
    require(set(data) == {'format', 'version', 'kind', 'id', 'created', 'names', 'files'})
    require(type(data['created']) is int and 0 < data['created'] < 2**40)
    require(isinstance(data['files'], dict))
    identity(dict(id=data['id'], names=data['names']))
    return data


def sample(row):
    seq, utc, local, address, raw, value, unit, quality, frame = row
    require(type(seq) is int and 0 < seq < 2**63 and type(utc) is int and 0 < utc < 2**40)
    require(address in PLAN or address in HISTORY)
    require(isinstance(local, str) and len(local) <= 48 and local.isprintable())
    stamp = datetime.fromisoformat(local)
    # The collector stores whole UTC seconds but retains local microseconds.
    require(stamp.tzinfo is not None and int(stamp.timestamp()) == utc)
    require(value is None or type(value) in (float, int) and math.isfinite(value))
    for text in (quality, unit):
        require(isinstance(text, str) and len(text) <= 48 and text.isprintable())
    require(0 < len(raw) <= 84 and 0 < len(frame) <= 128)
    return (seq, utc, local, address, bytes.fromhex(raw), value, unit, quality, bytes.fromhex(frame))


def survey(data):
    require(isinstance(data, dict) and len(data) <= 2048)
    for key, pair in data.items():
        require(re.fullmatch('[0-9A-F]{4}', key) and isinstance(pair, list) and len(pair) == 2
                and type(pair[0]) is int and 0 < pair[0] < 2**40
                and re.fullmatch('(?:[a-fA-F0-9]{2}){1,42}', pair[1]))


def load(path):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= LIMIT)
    return json.loads(path.read_bytes())


_ENCODER = json.JSONEncoder(allow_nan=False, separators=(',', ':'))


def encode(obj):
    return _ENCODER.encode(obj).encode() + b'\n'


def host(name):
    require(isinstance(name, str) and len(name) <= 253 and all(
        re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label)
        for label in name.split('.')))
    return name


def panel_options(files):
    from equipment import panel_profile
    profile = ETC/'panel-profile.json'
    options = panel_profile(profile)
    unit = Path('/etc/systemd/system/optoberry-panel.service')
    overrides = unit.with_name(unit.name+'.d')
    for path in [unit, *sorted(overrides.glob('*.conf'))]:
        if not path.exists():
            continue
        section = ''
        for line in path.read_text().splitlines():
            line = line.strip()
            if line.startswith('['):
                section = line
            if section != '[Service]' or line.partition('=')[0].strip() != 'ExecStart':
                continue
            args = shlex.split(line.partition('=')[2])
            if not args:
                continue
            require(args[:3] == ['/usr/bin/python3', '-B', '/opt/optoberry/panel/diagnostics.py'])
            args = args[3:]
            if args == ['--installed-profile']:
                continue
            options = dict(live=False, equipment=False)
            while args:
                arg = args.pop(0)
                if arg == '--live-display':
                    options['live'] = True
                else:
                    require(arg == '--equipment-file' and args and not options['equipment'])
                    source = Path(args.pop(0))
                    require(source.parent == ETC and source.suffix == '.json')
                    files['equipment.json'] = load(source)
                    options['equipment'] = True
    require(not options['equipment'] or 'equipment.json' in files)
    return options


def system_options(files):
    cfg = tomllib.loads((ETC/'config.toml').read_text())
    require(type(cfg.get('writes_enabled')) is bool and
            cfg in (READ_ONLY, dict(writes_enabled=True, allow=['room_normal'])))
    files['config.toml'] = READ_ONLY
    files['panel-profile.json'] = panel_options(files)
    for name in ('mqtt.env', 'channels.json'):
        path = ETC/name
        if not path.exists():
            path = ETC/(name+'.pending')
        if not path.exists():
            continue
        require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 65536)
        if name == 'mqtt.env':
            matches = [line.strip().split('=', 1)[1] for line in path.read_text().splitlines()
                       if line.strip().startswith('MQTT_HOST=')]
            require(len(matches) == 1)
            files[name+'.pending'] = host(matches[0])
        else:
            files[name+'.pending'] = load(path)


def channels(mapping):
    require(isinstance(mapping, dict) and len(mapping) == 23)
    names = set()
    for addr, row in mapping.items():
        require(addr in PLAN or addr in ('check', 'time'))
        require(isinstance(row, list) and len(row) in (4, 5)
                and all(isinstance(s, str) and len(s) <= 128 and s.isprintable() for s in row)
                and re.fullmatch('[a-z][a-z0-9_]{0,63}', row[0]) and row[0] not in names)
        names.add(row[0])


def validate_files(kind, files, stage):
    from equipment import inventory, panel_profile
    from diagnostics import display_reference, display_observations
    require(set(files) <= (SETTINGS | OPTIONS if kind == 'system'
                           else {'surveys.json', 'restored-surveys.json'}))
    for name, value in files.items():
        path = stage/name
        if name == 'config.toml':
            # Stock installer already supplied the only allowed restore policy.
            require(value == READ_ONLY and value['writes_enabled'] is False)
            continue
        if name == 'mqtt.env.pending':
            path.write_text('MQTT_HOST=' + host(value) + '\n')
            continue
        if name in FLAGS:
            require(value is True)
            path.touch()
            continue
        path.write_bytes(encode(value))
        if name == 'panel-profile.json':
            require(not panel_profile(path)['equipment'] or 'equipment.json' in files)
        elif name == 'channels.json.pending':
            channels(value)
        elif name == 'equipment.json':
            inventory(path)
        elif name == 'initial.json':
            survey(value)
        elif name in ('surveys.json', 'restored-surveys.json'):
            require(isinstance(value, list) and len(value) <= 30)
            for record in value:
                survey(record)
        elif name == 'display-reference.json':
            require(display_reference(path) == value and isinstance(value, dict))
        elif name == 'display-observations.json':
            require(display_observations(path) == value and isinstance(value, dict))


def publish(stage, target):
    """No replacement, including broken links. Roll back this operation on failure."""
    for path in stage.iterdir():
        if os.path.lexists(target/path.name):
            raise FileExistsError(path.name)
    linked = []
    try:
        for path in sorted(stage.iterdir()):
            out = target/path.name
            os.link(path, out)
            linked.append(out)
    except BaseException:
        for out in linked:
            out.unlink()
        raise


def register(rename):
    path = ETC/PROFILE
    uid = identity(load(path))['id'] if rename else str(uuid4())
    names = []
    for label in ('Casa / Home', 'Impianto / Plant'):
        while True:
            name = input(label + ': ').strip()
            if name.isprintable() and 0 < len(name) <= 64:
                names.append(name)
                break
            print('1–64 caratteri / characters')
    with tempfile.TemporaryDirectory(dir=ETC) as tmp:
        new = Path(tmp)/PROFILE
        new.write_bytes(encode(identity(dict(id=uid, names=names))))
        if rename:
            new.replace(path)
        else:
            os.link(new, path)


def diagnostic_run(row, ends):
    require(isinstance(row,list) and len(row)==10)
    source, first, last, start, end, raw, quality, boundary, clock, ref = row
    require(source in messages.SOURCES and quality=='raw')
    require(type(first) is type(last) is int and ends.get(source,0)<first<=last<2**63-1)
    require(type(start) is type(end) is int and 0<start<=end<2**40)
    require(first!=last or start==end)
    require(boundary in ('initial','gap','clock','change'))
    require(isinstance(raw,str) and re.fullmatch('[0-9A-F]{18}' if source=='0710' else '[0-9A-F]{64}',raw))
    if clock is not None or ref is not None:
        require(type(clock) is int and 0<clock<=start<=clock+130)
        require(isinstance(ref,str) and re.fullmatch('[0-9A-F]{16}',ref))
    ends[source]=last
    return source,first,last,start,end,bytes.fromhex(raw),quality,boundary,clock,bytes.fromhex(ref) if ref else None


def diagnostics(db):
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'message_runs_v1' in tables:
        ends={}
        for row in db.execute("""SELECT source,first_seq,last_seq,first_utc,last_utc,hex(raw),
                quality,boundary,clock_utc,CASE WHEN clock_raw IS NOT NULL THEN hex(clock_raw) END
                FROM message_runs_v1 ORDER BY source,first_seq"""):
            diagnostic_run(list(row),ends)
            yield 'run', row
    if 'message_display_v1' in tables:
        for key,at,text in db.execute('SELECT * FROM message_display_v1 ORDER BY evidence'):
            rows=json.loads(text)
            messages.batch_payload(key,at,rows)
            yield 'batch', (key,at,rows)


def advance_sequence(db, high):
    if high:
        if not db.execute("UPDATE main.sqlite_sequence SET seq=max(seq,?) WHERE name='samples'",(high,)).rowcount:
            db.execute("INSERT INTO main.sqlite_sequence VALUES('samples',?)",(high,))


def write_archive(stream, kind, stage, check=None):
    system = kind == 'system'
    profile = identity(load(ETC/PROFILE))
    folder = ETC if system else STATE
    files = {}
    for name in SETTINGS if system else ['surveys.json', 'restored-surveys.json']:
        path = folder/name
        require(not path.is_symlink())
        if path.exists():
            require(path.is_file())
            files[name] = True if name in FLAGS else load(path)
    if system:
        system_options(files)
    validate_files(kind, files, stage)
    meta = dict(format='optoberry', version=3 if system else 4, kind=kind, created=int(time.time()),
                files=files, **profile)
    if not system:
        # Keep names out of telemetry archives.
        meta['names'] = ['-', '-']
    line = encode(meta)
    require(len(line) <= LIMIT)
    stream.write(line)
    count = 0
    if not system:
        path = STATE/'data.sqlite'
        require(path.is_file() and not path.is_symlink())
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('BEGIN')
            for record in db.execute('SELECT seq,utc,local_time,address,hex(raw),value,unit,quality,hex(frame) FROM samples ORDER BY seq'):
                sample(record)
                count += 1
                require(count <= MAX_ROWS)
                if check and count % 4096 == 0:
                    check()
                stream.write(encode(record))
            totals=dict(run=0,batch=0)
            for tag, payload in diagnostics(db):
                totals[tag]+=1
                total=count+sum(totals.values())
                require(total<=MAX_ROWS)
                if check and total%4096==0:
                    check()
                line=encode({tag:payload})
                require(len(line)<=8192)
                stream.write(line)
    stream.write(encode(dict(rows=count, **({} if system else totals))))
    return count


def read_archive(stream, stage, expected, check=None):
    from optoberry import database
    line = stream.readline(LIMIT+1)
    require(len(line) <= LIMIT)
    meta = header(json.loads(line))
    kind = meta['kind']
    require(expected == kind)
    files = meta['files']
    if kind == 'system' and meta['version'] == 3:
        require({'config.toml', 'panel-profile.json'} <= set(files))
    if kind == 'history' and 'surveys.json' in files:
        files.setdefault('restored-surveys.json', files['surveys.json'])
    validate_files(kind, files, stage)
    if kind == 'system':
        profile = identity(dict(id=meta['id'], names=meta['names']))
        (stage/PROFILE).write_bytes(encode(profile))
    db = database(stage/'data.sqlite') if kind == 'history' else None
    count = previous = 0
    ends={}
    totals=dict(run=0,batch=0) if meta['version']==4 else {}
    limit=8192 if totals else 2048
    try:
        while True:
            line = stream.readline(limit+1)
            require(0 < len(line) <= limit)
            row = json.loads(line)
            if isinstance(row, dict) and 'rows' in row:
                require(row==dict(rows=count,**totals) and all(type(v) is int for v in row.values()))
                require(not stream.read(1))
                break
            total=count+sum(totals.values())
            require(db is not None and total<MAX_ROWS)
            if check and total%4096==0:
                check()
            if isinstance(row,dict):
                require(len(row)==1)
                tag,payload=next(iter(row.items()))
                require(tag in totals and isinstance(payload,list))
                if tag=='run':
                    require(not totals['batch'])
                    db.execute('INSERT INTO message_runs_v1 VALUES(?,?,?,?,?,?,?,?,?,?)',
                               diagnostic_run(payload,ends))
                else:
                    require(len(payload)==3 and messages.display_batch(db,*payload))
                totals[tag]+=1
                continue
            require(isinstance(row,list) and len(line)<=2048 and not any(totals.values()))
            record = sample(row)
            require(record[0] > previous)
            previous = record[0]
            db.execute('INSERT INTO samples VALUES(?,?,?,?,?,?,?,?,?)', record)
            count += 1
        if db is not None:
            advance_sequence(db,max(ends.values(),default=0))
            db.execute('INSERT INTO restored VALUES (?)', (previous,))
            db.commit()
            require(db.execute('PRAGMA integrity_check').fetchall() == [('ok',)])
    finally:
        if db is not None:
            db.close()
    return meta, count


def export(args, check=None):
    out = args.archive.absolute()
    require(args.key.is_file() and args.key.stat().st_size <= 256)
    public = args.key.read_text('ascii').strip()
    require(re.fullmatch('age1[a-z0-9]{58}', public))
    require(not os.path.lexists(out) and out.suffix == '.age')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp, tempfile.TemporaryDirectory(dir=ETC) as scratch:
        encrypted = Path(tmp)/'archive'
        with encrypted.open('xb') as dest, subprocess.Popen(
                ['/usr/bin/age', '-r', public], stdin=subprocess.PIPE, stdout=dest) as proc:
            with proc.stdin:
                def guard():
                    check(os.fstat(dest.fileno()).st_size)
                count = write_archive(proc.stdin, args.kind, Path(scratch), guard if check else None)
            require(proc.wait() == 0)
            os.fsync(dest.fileno())
        if check:
            check(encrypted.stat().st_size)
        os.link(encrypted, out)
    print('OK ·', args.kind, '·', count)


def restore(args):
    import pwd
    system = args.kind == 'system'
    apply = args.action == 'restore'
    target = ETC if system else STATE
    key = args.key
    require(key.is_file() and not key.is_symlink() and not stat.S_IMODE(key.stat().st_mode) & 0o077)
    require(args.archive.is_file() and not args.archive.is_symlink())
    if apply:
        import fcntl
        lock = os.open(ETC/'config.toml', os.O_RDONLY)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(read_only_defaults() and not STATE.is_symlink() and
                (not STATE.exists() or not any(STATE.iterdir())))
        if system:
            require({p.name for p in ETC.iterdir()} == {'config.toml'})
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)
        with args.archive.open('rb') as src, subprocess.Popen(
                ['/usr/bin/age', '-d', '-i', str(key.absolute())], stdin=src,
                stdout=subprocess.PIPE) as proc:
            with proc.stdout:
                meta, count = read_archive(proc.stdout, stage, args.kind)
            require(proc.wait() == 0)
        if not system or os.path.lexists(ETC/PROFILE):
            require(identity(load(ETC/PROFILE))['id'] == meta['id'])
        print(args.kind, datetime.fromtimestamp(meta['created']).isoformat(), '·', count)
        if not apply:
            print('OK')
            return
        if system:
            print(*meta['names'], sep=' / ')
        require(input('Conferma / Confirm: RESTORE > ') == 'RESTORE')
        owner = pwd.getpwnam('optoberry')
        for path in stage.iterdir():
            if path.name != PROFILE and not path.name.endswith('.pending'):
                os.chown(path, 0 if system else owner.pw_uid, owner.pw_gid)
                path.chmod(0o640 if system else 0o600)
        if not system and not target.exists():
            os.chown(stage, owner.pw_uid, owner.pw_gid)
            stage.rename(target)
        else:
            publish(stage, target)
        print('OK')


def read_only_defaults():
    cfg = tomllib.loads((ETC/'config.toml').read_text())
    return cfg == READ_ONLY and cfg['writes_enabled'] is False


def browse(day, address):
    """Read restored rows only, in UTC, without touching live state."""
    from datetime import date, timezone
    path = STATE/'data.sqlite'
    require(path.is_file() and not path.is_symlink())
    if day == 'surveys':
        print(json.dumps(load(STATE/'restored-surveys.json')))
        return
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        last = db.execute('SELECT max(last_seq) FROM restored').fetchone()[0]
        require(last is not None)
        if not day:
            for row in db.execute("SELECT date(utc,'unixepoch'),count(*) FROM samples "
                                  "WHERE seq<=? GROUP BY 1 ORDER BY 1", (last,)):
                print(*row)
            return
        start = int(datetime.combine(date.fromisoformat(day), datetime.min.time(), timezone.utc).timestamp())
        require(address in PLAN or address in HISTORY)
        for record in db.execute('SELECT utc,local_time,address,value,unit,quality,hex(raw) FROM samples '
                                 'WHERE seq<=? AND utc>=? AND utc<? AND address=? ORDER BY utc,seq',
                                 (last, start, start+86400, address)):
            print(json.dumps(record))


def main(argv):
    import fcntl
    parser = argparse.ArgumentParser(prog='optoberry.py backup')
    subs = parser.add_subparsers(dest='action', required=True)
    view = subs.add_parser('browse')
    view.add_argument('day', nargs='?', help='YYYY-MM-DD UTC or surveys')
    view.add_argument('address', nargs='?')
    for action in ('init', 'rename'):
        subs.add_parser(action)
    for action in ('export', 'verify', 'restore'):
        operation = subs.add_parser(action)
        operation.add_argument('kind', choices=['system', 'history'])
        operation.add_argument('archive', type=Path)
        operation.add_argument('key', type=Path, help='public recipient for export, private identity otherwise')
    if not argv:
        print('Backup · 1 Esporta / Export   2 Verifica / Verify   3 Ripristina / Restore   4 Rinomina / Rename')
        choice = input('> ')
        if choice not in ('1', '2', '3', '4'):
            return
        argv = [['export'], ['verify'], ['restore'], ['rename']][int(choice)-1]
        if choice != '4':
            argv.append(input('system / history > '))
    if len(argv) == 2 and argv[0] in ('export', 'verify', 'restore') and argv[1] in ('system', 'history'):
        argv += [input('Archivio / Archive > '),
                 input('Chiave pubblica / Public key > ' if argv[0] == 'export' else 'Chiave privata / Private key > ')]
    args = parser.parse_args(argv)
    os.umask(0o077)
    try:
        require(os.geteuid() == 0)
        lock = os.open(ETC, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == 'browse':
                browse(args.day, args.address)
            elif args.action in ('init', 'rename'):
                register(args.action == 'rename')
            elif args.action == 'export':
                export(args)
            else:
                restore(args)
        finally:
            os.close(lock)
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, AttributeError,
            RecursionError, OverflowError, EOFError):
        raise SystemExit('Backup interrotto / Backup stopped. Check input, permissions, identity and destination.')
