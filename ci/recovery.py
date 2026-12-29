"""Run only in a freshly installed, disposable --recover container."""
from pathlib import Path
import json
import os
import shutil
import sqlite3
import subprocess as sp
import sys
import tempfile
from datetime import datetime, timezone
import time

app = Path('/opt/optoberry/current/optoberry.py')
etc = Path('/etc/optoberry')
state = Path('/var/lib/optoberry')
assert Path('/.dockerenv').exists() and not state.exists()
assert list(etc.iterdir()) == [etc/'config.toml']
sys.path.insert(0, str(app.parent))
from optoberry import database


def run(*args, answer='', ok=True):
    result = sp.run([sys.executable, '-B', app, 'backup', *args], input=answer,
                    capture_output=True, text=True, timeout=30)
    assert (result.returncode == 0) == ok, (args[:2], result.returncode, result.stderr[-350:])
    return result.stdout


def profile():
    return json.loads((etc/'installation.json').read_bytes())


def fixture(name, obj):
    return sp.run(['age', '-r', recipient], input=json.dumps(obj).encode()+b'\n{"rows":0}\n',
                  stdout=open(name, 'xb'), check=True)


with tempfile.TemporaryDirectory() as test:
    os.chdir(test)
    sp.run(['age-keygen', '-o', 'key'], stderr=sp.DEVNULL, check=True)
    recipient = sp.check_output(['age-keygen', '-y', 'key'], text=True).strip()
    Path('pub').write_text(recipient)
    run('init', answer='House A\nPlant A\n')
    uid = profile()['id']
    run('rename', answer='House B\nPlant B\n')
    assert profile() == dict(id=uid, names=['House B', 'Plant B'])
    shutil.copy('/src/examples/equipment.json', etc/'equipment.json')
    (etc/'wo1c.enabled').touch()
    (etc/'frost24.until').write_text('123')
    (etc/'config.toml').write_text('writes_enabled = true\nallow = ["room_normal"]\n')
    (etc/'mqtt.env').write_text('MQTT_HOST=broker.example.invalid\nIGNORED=synthetic-excluded\n')
    mapping = json.loads(sp.check_output(['python3','-B','/src/src/mqtt_examples.py','channels']))
    mapping['0105'][1] = 'Example inlet'
    (etc/'channels.json').write_text(json.dumps(mapping))
    override = Path('/etc/systemd/system/optoberry-panel.service.d')
    override.mkdir()
    (etc/'equipment.json').rename(etc/'example.json')
    (override/'override.conf').write_text('[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B '
        '/opt/optoberry/panel/diagnostics.py --live-display --equipment-file /etc/optoberry/example.json\n')
    state.mkdir()
    (state/'surveys.json').write_text('[{"0105":[100,"0000"]}]')
    db = database(state/'data.sqlite')
    now = int(time.time())-5
    local = datetime.fromtimestamp(now, timezone.utc).replace(microsecond=372451).astimezone().isoformat()
    db.execute('INSERT INTO commands VALUES(1,2,3,"ignored")')
    db.executemany('INSERT INTO samples VALUES(?,?,?,?,?,?,?,?,?)',
                   ((i, now, local, '0105', bytes(2), 1.5, '°C', 'ok', bytes(10))
                    for i in range(1, 2001)))
    old = now-20*86400
    stamp = datetime.fromtimestamp(old, timezone.utc)
    db.execute('INSERT INTO samples VALUES(?,?,?,?,?,?,?,?,?)',
               (2001,old,stamp.isoformat(),'0105',bytes(2),17.25,'°C','ok',bytes(10)))
    db.commit()
    assert 'OK' in run(answer='1\nsystem\nsys.age\npub\n')
    plain = sp.check_output(['age','-d','-i','key','sys.age'])
    assert all(x not in plain for x in [b'synthetic-excluded', b'room_normal', b'ExecStart', b'example.json'])
    assert json.loads(plain.splitlines()[0])['files']['config.toml'] == dict(writes_enabled=False,allow=[])
    run('export','history',answer='data.age\npub\n')
    sp.run(['age-keygen', '-o', 'wrong'], stderr=sp.DEVNULL, check=True)
    run('verify','history','data.age','wrong',ok=False)
    run('verify','system',answer='sys.age\nkey\n')
    db.close()
    for kind, file in [('system','sys.age'), ('history','data.age')]:
        run('verify',kind,file,'key')
        run('export',kind,file,'pub',ok=False)
        assert uid.encode() not in Path(file).read_bytes() and Path(file).stat().st_mode & 0o077 == 0
    run('restore','history','data.age','key',answer='RESTORE\n',ok=False)
    assert sqlite3.connect(state/'data.sqlite').execute('SELECT count(*) FROM samples').fetchone()==(2001,)
    # Simulate fresh storage. Only the stock read-only permissions survive.
    state.rename('source-data')
    etc.rename('source-settings')
    etc.mkdir()
    (override/'override.conf').rename('source-override')
    shutil.copy('/src/examples/config.toml',etc/'config.toml')
    run('init',answer='House B\nPlant B\n')
    other = profile()['id']
    assert other != uid
    for kind, file in [('system','sys.age'), ('history','data.age')]:
        run('restore',kind,file,'key',answer='RESTORE\n',ok=False)
    assert profile()['id'] == other and not state.exists()
    (etc/'installation.json').rename('other')
    legacy = dict(format='optoberry',version=1,id=uid,kind='system',
                  home='House B',plant='Plant B',created=now,files={})
    fixture('future.age', dict(legacy,version=99))
    fixture('path.age', dict(legacy,files={'../unexpected': True}))
    for file in ('future.age','path.age','data.age'):
        run('restore','system',file,'key',answer='RESTORE\n',ok=False)
    run('restore','system','sys.age','key',answer='NO\n',ok=False)
    assert list(etc.iterdir()) == [etc/'config.toml']
    fixture('legacy.age',legacy)
    run('restore','system','legacy.age','key',answer='RESTORE\n')
    assert profile() == dict(id=uid,names=['House B','Plant B'])
    (etc/'installation.json').rename('migrated')
    v2 = dict(legacy,version=2,names=[legacy['home'],legacy['plant']])
    del v2['home'],v2['plant']
    fixture('v2.age',v2)
    run('verify','system','v2.age','key')
    fixture('unsafe.age',dict(v2,version=3,files={
        'panel-profile.json':dict(live=False,equipment=False),
        'config.toml':dict(writes_enabled=True,allow=['room_normal'])}))
    run('restore','system','unsafe.age','key',answer='RESTORE\n',ok=False)
    assert list(etc.iterdir()) == [etc/'config.toml']
    run('restore','system','sys.age','key',answer='RESTORE\n')
    assert profile()['id']==uid and (etc/'wo1c.enabled').exists() and not state.exists()
    assert (etc/'installation.json').stat().st_mode & 0o077 == 0
    assert (etc/'config.toml').read_bytes() == Path('/src/examples/config.toml').read_bytes()
    assert (etc/'equipment.json').exists() and not (etc/'channels.json').exists()
    assert not (etc/'mqtt.env').exists()
    assert (etc/'mqtt.env.pending').read_text() == 'MQTT_HOST=broker.example.invalid\n'
    assert json.loads((etc/'channels.json.pending').read_bytes()) == mapping
    assert (etc/'channels.json.pending').stat().st_mode & 0o077 == 0
    assert not Path('/etc/systemd/system/optoberry-mqtt.service').exists()
    assert json.loads((etc/'panel-profile.json').read_bytes()) == dict(live=True,equipment=True)
    assert not (etc/'frost24.until').exists()
    damaged = bytearray(Path('data.age').read_bytes())
    damaged[-1] ^= 1
    Path('bad.age').write_bytes(damaged)
    run('restore','history','bad.age','key',answer='RESTORE\n',ok=False)
    assert not state.exists()
    run('restore','history',answer='data.age\nkey\nRESTORE\n')
    db = sqlite3.connect(state/'data.sqlite')
    assert db.execute('SELECT count(*) FROM samples').fetchone()==(2001,)
    assert db.execute('SELECT count(*) FROM commands').fetchone()==(0,)
    assert db.execute('SELECT local_time FROM samples WHERE seq=1').fetchone()==(local,)
    assert (state/'surveys.json').read_bytes().strip()==Path('source-data/surveys.json').read_bytes()
    assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    sp.run(['sh','/src/scripts/install-panel.sh'], check=True)
    output = sp.run(['runuser','-u','optoberry','--','python3','-B','/opt/optoberry/panel/history.py'],
                    cwd='/',
                    input='["0105",1]\n', text=True, capture_output=True, check=True)
    assert sum(row[-1] for row in json.loads(output.stdout)['points']) == 2000
    db.close()
    # Start the installed panel with its actual unit arguments and service groups.
    import grp
    import pwd
    import urllib.request
    import shlex
    panel = pwd.getpwnam('optoberry-panel')
    unit = Path('/etc/systemd/system/optoberry-panel.service').read_text()
    command = shlex.split(next(x[10:] for x in unit.splitlines() if x.startswith('ExecStart=')))
    proc = sp.Popen(command, cwd='/', user=panel.pw_uid, group=panel.pw_gid,
                    extra_groups=[grp.getgrnam('optoberry').gr_gid], stdout=sp.DEVNULL)
    try:
        http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(50):
            try:
                with http.open('http://127.0.0.1:8787/equipment.json',timeout=2) as response:
                    assert json.load(response)[0]['model']=='Example T'
                break
            except OSError:
                time.sleep(.1)
        else:
            raise AssertionError('Panel unavailable')
        with http.open('http://127.0.0.1:8787/settings.json',timeout=2) as response:
            assert json.load(response)['liveDisplay'] is True
    finally:
        proc.terminate()
        proc.wait(timeout=5)
    (state/'surveys.json').write_text('[]')
    for day in (0,10):
        sp.run(['runuser','-u','optoberry','--','python3','-B','-c',
                'import optoberry as ob; db=ob.database(ob.STATE/"data.sqlite"); '
                'db.execute("INSERT INTO samples(utc) VALUES (10)"); '
                f'ob.prune(db,{now+day*86400}); db.close()'],cwd=app.parent,check=True)
        assert json.loads(run('browse',stamp.date().isoformat(),'0105'))[3] == 17.25
        assert stamp.date().isoformat() in run('browse')
        assert json.loads(run('browse','surveys')) == [{'0105':[100,'0000']}]
    assert sqlite3.connect(state/'data.sqlite').execute('SELECT count(*) FROM samples').fetchone()==(2001,)
    run('export','system','again.age','pub')
    run('verify','system','again.age','key')
    run('export','history','again-data.age','pub')
    run('verify','history','again-data.age','key')
    print('OK · panel HTTP, MQTT pending, 20-day sample after two prunes and restarts')
    print('OK · real backup CLI, age, SQLite, two identities, migration, tamper, rollback')
