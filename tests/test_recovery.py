"""Only synthetic local data. No service commands or hardware."""
import asyncio
import io
import message_log as ml
from test_message_log import frame
import contextlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import backup as b
import recovery as r
from optoberry import database
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'gateway'))
import server


def fixture(root):
    for folder in ('config','state','jobs'):
        (root/folder).mkdir()
    etc, state = root/'config', root/'state'
    (etc/b.PROFILE).write_bytes(b.encode(dict(id=str(uuid4()), names=['Demo','Plant'])))
    (etc/'config.toml').write_text('writes_enabled=false\nallow=[]\n')
    (etc/'panel-profile.json').write_bytes(b.encode(dict(live=True,equipment=False)))
    (state/'surveys.json').write_bytes(b.encode([{'0105':[12,'1234']}]))
    with contextlib.closing(database(state/'data.sqlite')) as db:
        db.executemany("INSERT INTO samples VALUES(?,10,'1970-01-01T00:00:10+00:00','0105',X'00',1,'C','ok',X'1234')",
                       [(i,) for i in range(1,21)])
        db.commit()


class Recovery(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name)
        fixture(root)
        # Clean installs run tests as root before the service account exists.
        # Limit the ownership lookup to the synthetic fixture.
        if getattr(r.os, 'getuid', lambda: -1)() == 0:
            import pwd
            account = pwd.getpwuid(0)
            lookup = patch.object(pwd, 'getpwnam', return_value=account)
            lookup.start()
            self.addCleanup(lookup.stop)
        for obj, key, value in [(b,'ETC',root/'config'), (b,'STATE',root/'state'),
                                (r,'ROOT',root/'jobs'), (server,'RECOVERY',str(root/'api'))]:
            p = patch.object(obj, key, value)
            p.start()
            self.addCleanup(p.stop)
        self.gate = server.Access(['example.test'], b'fixture', b'', root/'password')
        self.password = 'synthetic-only'
        self.gate.change(self.password.encode())
        self.gate.sessions['example.test','test'] = time.monotonic()+300
        self.client = TestClient(TestServer(self.gate.app()))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.headers = {'Host':'example.test','Origin':'https://example.test',
                        'X-OptoBerry':'1', 'Cookie':server.COOKIE+'=test'}

    async def request(self, action, **args):
        return await self.client.post('/recovery/'+action,json=args,headers=self.headers)

    async def post(self, action, **args):
        resp = await self.request(action,**args)
        self.assertEqual(resp.status,200)
        return await resp.json()

    async def test_access(self):
        for k in ('Origin','X-OptoBerry','Cookie'):
            value = self.headers.pop(k)
            self.assertIn((await self.request('profile')).status,(401,403))
            self.headers[k] = value
        for action in ('rename','export','upload','apply'):
            self.assertEqual((await self.request(action,password='wrong')).status,403)
        self.assertEqual(r.profile()['names'],['Demo','Plant'])

    def test_limits_and_owner(self):
        import io
        worker = r.Worker()
        with patch.object(r.shutil, 'disk_usage') as space:
            space.return_value.free = 0
            args = dict(kind='history', size=r.MAX)
            self.assertEqual(worker.dispatch('upload','a',args),dict(error='space'))
            with self.assertRaises(ValueError):
                r.reserve(self.root)
            space.return_value.free = 4000*1024**2
            job = worker.dispatch('upload','a',args)
            for size in (0, True, r.MAX+1):
                with self.assertRaises(ValueError):
                    worker.dispatch('upload','a',dict(args, size=size))
            with self.assertRaises(ValueError):
                worker.dispatch('cancel','b',job)
            self.assertEqual(worker.job,job['job'])
            worker.dispatch('cancel','a',job)
            self.assertFalse(worker.folder.exists())
        with patch.object(b,'MAX_ROWS',19), self.assertRaises(ValueError):
            b.write_archive(io.BytesIO(),'history',self.root)

    async def test_stale_preview(self):
        worker = r.Worker()
        worker.job, worker.owner, worker.kind = 'demo','a','history'
        worker.until = time.monotonic()+1200
        worker.folder = self.root
        worker.preview_profile = r.profile()
        worker.start('inspect',lambda: {})
        await worker.task
        r.rename(['New','Plant'])
        self.assertEqual(worker.dispatch('apply','a',dict(job='demo')),dict(error='conflict'))

    def test_partial_system_failure_rolls_back(self):
        stage = self.root/'stage'
        stage.mkdir()
        (stage/b.PROFILE).write_bytes(b.encode(dict(r.profile(),names=['Next','Plant'])))
        (stage/'panel-profile.json').write_bytes(b.encode(dict(live=False,equipment=False)))
        before = {p.name:p.read_bytes() for p in b.ETC.iterdir()}
        put = r.atomic
        def fail_once(path, data, private=False):
            if path.name == 'panel-profile.json' and data != before[path.name]:
                raise OSError()
            put(path, data, private)
        with patch.object(r,'atomic',side_effect=fail_once), self.assertRaises(OSError):
            r.install_system(stage)
        self.assertEqual(before,{p.name:p.read_bytes() for p in b.ETC.iterdir()})

    def seed_diagnostics(self):
        frames=[[100+i,frame(i,30-i,i%2).hex()] for i in range(30)]
        with contextlib.closing(database(b.STATE/'data.sqlite')) as db:
            ml.record(db,'0700',25,100,bytes(32),'raw',dict(utc=90,raw='00'*8,quality='raw'))
            ml.record(db,'0700',28,120,bytes(32),'raw')
            ml.display_batch(db,'photo',None,[dict(id=1,source='WO1C',wall='2025-01-01T10:00',code='2C',state='end')])
            ml.display_batch(db,'memory',129,dict(revision='204d041a0000044e',frames=frames))
            db.commit()

    def test_history_versions(self):
        self.seed_diagnostics()
        out=io.BytesIO()
        b.write_archive(out,'history',self.root)
        items=list(map(json.loads,out.getvalue().splitlines()))
        self.assertEqual(items[0]['version'],4)
        self.assertEqual(items[-1],dict(rows=20,run=1,batch=2))
        def restore(rows):
            with tempfile.TemporaryDirectory() as d:
                stream=io.BytesIO(b''.join(map(b.encode,rows)))
                b.read_archive(stream,Path(d),'history')
                with contextlib.closing(database(Path(d)/'data.sqlite')) as db:
                    return db.execute('INSERT INTO samples(utc) VALUES(1)').lastrowid, ml.display_history(db)
        seq,events=restore(items)
        self.assertEqual((seq,len(events)),(29,15))
        for version in (2,3):
            old=[dict(items[0],version=version),*items[1:21],dict(rows=20)]
            self.assertEqual(restore(old),(21,None))
        for index,value in [(0,'9999'),(5,'ZZ'),(8,9999),(6,'bad')]:
            bad=json.loads(json.dumps(items))
            bad[21]['run'][index]=value
            with self.assertRaises(ValueError):
                restore(bad)
        for change in ('revision','frames','checksum','count','duplicate'):
            bad=json.loads(json.dumps(items))
            data=bad[22]['batch'][2]
            if change=='revision': data['revision']='unsupported'
            if change=='frames': data['frames'].pop()
            if change=='checksum': data['frames'][0][1]='00'*18
            if change=='count': bad[-1]['run']=2
            if change=='duplicate': bad.insert(22,bad[22])
            with self.assertRaises(ValueError):
                restore(bad)

    def test_diagnostic_merge(self):
        self.seed_diagnostics()
        with contextlib.closing(database(self.root/'data.sqlite')) as dest, contextlib.closing(
                database(b.STATE/'data.sqlite')) as src:
            src.backup(dest)
            dest.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            src.execute('UPDATE message_runs_v1 SET last_seq=25,last_utc=100')
            src.execute('DELETE FROM message_display_v1')
            src.commit()
            self.assertEqual(r.merge(self.root)['runs'],1)
            self.assertEqual(r.merge(self.root,True)['batches'],2)
            self.assertEqual(r.merge(self.root,True)['batches'],0)
            ml.record(src,'0700',31,135,bytes(32),'raw')
            src.commit()
            self.assertEqual(r.merge(self.root,True)['runs'],0)
            self.assertEqual(src.execute('SELECT last_seq FROM message_runs_v1').fetchone(),(31,))
            src.execute('DELETE FROM message_runs_v1')
            src.execute("UPDATE message_display_v1 SET acquired=111 WHERE evidence='memory'")
            src.commit()
            with self.assertRaises(r.Conflict):
                r.merge(self.root,True)
            self.assertEqual(src.execute('SELECT count(*) FROM message_runs_v1').fetchone(),(0,))
            src.execute("UPDATE message_display_v1 SET acquired=129 WHERE evidence='memory'")
            ml.record(src,'0700',26,110,bytes(32),'raw')
            src.commit()
            for apply in (False,True):
                with self.assertRaises(r.Conflict):
                    r.merge(self.root,apply)

    def test_merge(self):
        with contextlib.closing(database(self.root/'data.sqlite')) as dest, contextlib.closing(
                database(b.STATE/'data.sqlite')) as src:
            src.backup(dest)
            dest.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            src.execute('DELETE FROM samples WHERE seq=2')
            src.execute('INSERT INTO samples(seq) VALUES(21)')
            src.commit()
            self.assertEqual(r.merge(self.root)['added'],1)
            self.assertEqual(r.merge(self.root,True)['added'],1)
            self.assertEqual(r.merge(self.root,True)['added'],0)
            self.assertEqual(src.execute('select count(*) from samples').fetchone(),(21,))
            src.execute('UPDATE samples SET value=42 where seq=1')
            src.commit()
            with self.assertRaises(r.Conflict):
                r.merge(self.root,True)

    async def wait(self, job):
        for _ in range(200):
            state = await self.post('status',job=job)
            if state.get('done') or 'error' in state:
                return state
            await asyncio.sleep(.05)
        self.fail('timeout')

    @unittest.skipUnless(Path('/usr/bin/age-keygen').is_file(), 'Debian age required')
    async def test_roundtrip(self):
        runner = web.AppRunner(r.app())
        await runner.setup()
        self.addAsyncCleanup(runner.cleanup)
        await web.UnixSite(runner,server.RECOVERY).start()
        original = r.profile()
        self.assertEqual((await self.post('profile'))['names'], original['names'])
        self.seed_diagnostics()
        with contextlib.closing(database(b.STATE/'data.sqlite')) as db:
            ml.display_batch(db,'partial',150,dict(revision='204d041a0000044e',partial=True,
                                                  frames=[[150,frame(0).hex()]]))
            db.commit()
        password = self.password
        for kind in ('system','history'):
            key = (await self.post('key'))['key']
            public = re.search('age1[a-z0-9]{58}',key)[0]
            job = (await self.post('export',kind=kind,password=password,public=public))['job']
            state = await self.wait(job)
            self.assertTrue(state.get('done'),state)
            data = await (await self.request('download',job=job)).read()
            self.assertEqual(len(data),state['size'])
            self.assertTrue(data.startswith(b'age-encryption.org/'))
            if kind=='system':
                await self.post('rename',names=['Later','Plant'],password=password)
                self.assertEqual(r.profile()['id'],original['id'])
            else:
                with contextlib.closing(database(b.STATE/'data.sqlite')) as db:
                    db.execute('DELETE FROM message_runs_v1')
                    db.execute('DELETE FROM message_display_v1')
                    db.execute('DELETE FROM samples WHERE seq=7')
                    db.execute('INSERT INTO samples(seq) VALUES(21)')
                    db.commit()

            async def check(blob,secret):
                j=(await self.post('upload',kind=kind,password=password,size=len(blob)))['job']
                for i in range(0,len(blob),300):
                    resp=await self.client.post('/recovery/chunk',data=blob[i:i+300],
                       headers={**self.headers,'X-Job':j,'X-Offset':str(i)})
                    self.assertEqual(resp.status,200)
                    await resp.read()
                await self.post('inspect',job=j,key=secret)
                return j,await self.wait(j)
            wrong=(await self.post('key'))['key']
            for blob,secret in ((data,wrong),(data[:-2],key)):
                j,answer=await check(blob,secret)
                self.assertIn('error',answer)
                self.assertEqual((await self.request('apply',job=j,password=password)).status,400)
            saved=r.profile()
            (b.ETC/b.PROFILE).write_bytes(b.encode(dict(saved,id=str(uuid4()))))
            j,answer=await check(data,key)
            self.assertEqual(answer.get('error'),'conflict')
            (b.ETC/b.PROFILE).write_bytes(b.encode(saved))
            j,answer=await check(data,key)
            self.assertTrue(answer.get('done'),answer)
            self.assertEqual(r.profile(),saved)
            if kind=='history':
                self.assertEqual((answer['runs'],answer['batches']),(1,3))
            await self.post('apply',job=j,password=password)
            self.assertTrue((await self.wait(j)).get('done'))
            self.assertEqual(r.profile(),original)
            await self.post('cancel',job=j)
        with contextlib.closing(database(b.STATE/'data.sqlite')) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM samples').fetchone(),(21,))
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',))
            self.assertEqual(len(ml.display_history(db)),15)
            self.assertEqual(db.execute('SELECT count(*) FROM message_display_v1').fetchone(),(3,))
            self.assertEqual(db.execute('SELECT last_seq FROM message_runs_v1').fetchone(),(28,))
            self.assertEqual(db.execute('SELECT count(*) FROM commands').fetchone(),(0,))
