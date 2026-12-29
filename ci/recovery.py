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
    (etc/'channels.json').write_text('{"ignored":1}')
    state.mkdir()
    (state/'surveys.json').write_text('[{"0105":[100,"0000"]}]')
    db = database(state/'data.sqlite')
    now = int(time.time())-5
    local = datetime.fromtimestamp(now, timezone.utc).replace(microsecond=372451).astimezone().isoformat()
    db.execute('INSERT INTO commands VALUES(1,2,3,"ignored")')
    db.executemany('INSERT INTO samples VALUES(?,?,?,?,?,?,?,?,?)',
                   ((i, now, local, '0105', bytes(2), 1.5, '°C', 'ok', bytes(10))
                    for i in range(1, 2001)))
    db.commit()
    assert 'OK' in run(answer='1\nsystem\nsys.age\npub\n')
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
    assert sqlite3.connect(state/'data.sqlite').execute('SELECT count(*) FROM samples').fetchone()==(2000,)
    # Simulate fresh storage. Only the stock read-only permissions survive.
    state.rename('source-data')
    etc.rename('source-settings')
    etc.mkdir()
    shutil.copy('source-settings/config.toml',etc/'config.toml')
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
    run('restore','system','sys.age','key',answer='RESTORE\n')
    assert profile()['id']==uid and (etc/'wo1c.enabled').exists() and not state.exists()
    assert (etc/'installation.json').stat().st_mode & 0o077 == 0
    assert (etc/'config.toml').read_bytes() == Path('/src/examples/config.toml').read_bytes()
    assert (etc/'equipment.json').exists() and not (etc/'channels.json').exists()
    assert not (etc/'frost24.until').exists()
    damaged = bytearray(Path('data.age').read_bytes())
    damaged[-1] ^= 1
    Path('bad.age').write_bytes(damaged)
    run('restore','history','bad.age','key',answer='RESTORE\n',ok=False)
    assert not state.exists()
    run('restore','history',answer='data.age\nkey\nRESTORE\n')
    db = sqlite3.connect(state/'data.sqlite')
    assert db.execute('SELECT count(*) FROM samples').fetchone()==(2000,)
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
    print('OK · real backup CLI, age, SQLite, two identities, migration, tamper, rollback')
