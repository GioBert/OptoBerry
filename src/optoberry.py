"""Single-owner serial reader with a local, privileged command socket."""
import json
import logging
import os
from pathlib import Path
import shutil
import signal
import socket
import sqlite3
import sys
import threading
import time
import tomllib
from datetime import datetime, timezone

import message_log
import message_scan
from protocol import Controller, PLAN, decode

STATE = Path('/var/lib/optoberry')
SOCKET = Path('/run/optoberry/control')
DEVICE = '/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0'
STOP = threading.Event()


def database(path):
    db = sqlite3.connect(path)
    db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=FULL;
        CREATE TABLE IF NOT EXISTS samples (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, utc INTEGER, local_time TEXT,
          address TEXT, raw BLOB, value REAL, unit TEXT, quality TEXT, frame BLOB);
        CREATE INDEX IF NOT EXISTS sample_time ON samples(utc);
        CREATE TABLE IF NOT EXISTS restored (last_seq INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS commands (
          created INTEGER PRIMARY KEY, previous INTEGER, target INTEGER, outcome TEXT);
    """)
    message_log.install(db)
    return db


def prune(db, now):
    last = db.execute('SELECT coalesce(max(last_seq),0) FROM restored').fetchone()[0]
    db.execute('DELETE FROM samples WHERE seq > ? AND utc < ?', (last, now-7*86400))
    db.commit()


# A failed serial exchange requires the normal session resynchronization.
# Keep the optional scanner out of subsequent reconnects during cooldown.
history_retry = 0


def session(db, cfg, server):
    global history_retry
    scanner = None
    import serial
    from serial.tools.list_ports import comports
    devices = [p.device for p in comports() if (p.vid,p.pid)==(0x1a86,0x7523)]
    if devices != [os.path.realpath(DEVICE)]:
        raise OSError('expected one CH340')
    with serial.Serial(DEVICE,4800,parity='E',stopbits=2,timeout=4,
                       write_timeout=2,exclusive=True) as port:
        controller = Controller(port)
        try:
            controller.start()
            logging.info('ID 204D, channels=%s writes=%s', len(PLAN), cfg['writes_enabled'])
            survey = None
            if cfg == {'writes_enabled': False, 'allow': []} and Path('/etc/optoberry/survey.enabled').is_file():
                try:
                    from survey import Survey
                    survey = Survey(STATE, SOCKET.parent)
                except (OSError, ValueError, ImportError, TypeError, KeyError):
                    logging.exception('Survey unavailable')
            trial = None
            if cfg == {'writes_enabled': False, 'allow': []} and Path('/etc/optoberry/validation.until').is_file():
                try:
                    from validation import Trial
                    trial = Trial(STATE)
                except (ImportError, OSError, ValueError, TypeError):
                    logging.exception('Validation unavailable')

            monitor = None
            if (cfg == {'writes_enabled': False, 'allow': []} and trial is None
                    and not Path('/etc/optoberry/validation.until').exists()
                    and Path('/etc/optoberry/wo1c.enabled').is_file()):
                from wo1c_live import Monitor
                monitor = Monitor(extended=True, db=db,
                                  preferences=Path('/etc/optoberry/display-preferences.enabled').is_file())
            campaign = None
            if monitor and Path('/etc/optoberry/frost24.until').is_file():
                try:
                    from frost24 import Campaign
                    campaign = Campaign(STATE)
                except (ImportError, OSError, ValueError):
                    logging.exception('Phase campaign unavailable')
            due = dict.fromkeys(PLAN, time.monotonic())
            latest = {}
            factor = None
            flush = rotate = 0
            while not STOP.is_set():
                now = time.monotonic()
                if now>=rotate:
                    if shutil.disk_usage(STATE).free<1_000_000_000:
                        raise OSError('low disk space')
                    prune(db, int(time.time()))
                    rotate = now+3600
                if now>=flush:
                    db.commit()
                    tmp = SOCKET.parent/'latest.tmp'
                    tmp.write_text(json.dumps(latest,ensure_ascii=False),encoding='utf8')
                    tmp.chmod(0o640)
                    tmp.replace(SOCKET.parent/'latest.json')
                    flush = now+5
                try:
                    client,_ = server.accept()
                except BlockingIOError:
                    client = None
                if client:
                    with client:
                        client.settimeout(1)
                        try:
                            req = json.loads(client.recv(1024))
                        except (OSError,ValueError):
                            req = None
                        result = controller.change(db,cfg,req) if isinstance(req,dict) else 'invalid'
                        if result in ('verified','uncertain'):
                            due['2000'] = 0
                        logging.info('Command: %s', result)
                        try:
                            client.sendall(result.encode())
                        except OSError:
                            pass
                k = min(due,key=due.get)
                if due[k]>now:
                    if (monitor and not STOP.is_set()
                            and due[k]-time.monotonic() > .70):
                        try:
                            monitor.tick(controller, latest, time.monotonic())
                        except (OSError, ValueError, KeyError, TypeError):
                            monitor = None
                            logging.exception('WO1C extension disabled')
                    if survey and due[k]-time.monotonic() > .34 and not STOP.is_set():
                        survey.tick(controller, latest, time.monotonic())
                    if (trial and not trial.off and not STOP.is_set()
                            and due[k]-time.monotonic() > .70
                            and not (survey and survey.pending)):
                        try:
                            trial.tick(controller, latest, time.monotonic())
                        except (OSError, ValueError, KeyError, TypeError):
                            trial.stop()
                            logging.exception('Validation disabled')

                    if (campaign and not campaign.off and monitor and monitor.confirmed
                            and not monitor.group and not STOP.is_set()
                            and due[k]-time.monotonic() > .50):
                        try:
                            campaign.tick(controller, latest, time.monotonic())
                        except (OSError, ValueError, KeyError, TypeError):
                            campaign.stop()
                            logging.exception('Phase campaign disabled')
                    # Reuse idle time only after all existing work has had its turn.
                    idle = time.monotonic()
                    if (monitor and monitor.confirmed and not monitor.group
                            and not STOP.is_set() and idle >= history_retry
                            and monitor.next-idle >= .40 and due[k]-idle >= .75
                            and (not survey or not survey.pending or survey.next-idle >= .27)
                            and (not campaign or campaign.off or campaign.next-idle >= .40)):
                        if scanner is None:
                            scanner = message_scan.Scanner(db)
                        try:
                            scanner.tick(controller,latest,idle,due[k])
                        except (OSError,ValueError):
                            history_retry = time.monotonic()+3600
                            logging.exception('A801 suspended for one hour')
                            raise
                    STOP.wait(max(0,min(idle+.15,due[k])-time.monotonic()))
                    continue
                raw = controller.read(k)
                stamp = datetime.now(timezone.utc)
                if k=='163F':
                    factor = raw[0]
                value,unit,quality = decode(k,raw,factor)
                utc = int(stamp.timestamp())
                row = db.execute('INSERT INTO samples VALUES(NULL,?,?,?,?,?,?,?,?)',
                    (utc,stamp.astimezone().isoformat(),k,raw,value,unit,quality,controller.frame))
                if k in message_log.SOURCES:
                    message_log.record(db,k,row.lastrowid,utc,raw,quality,latest.get('08E0'))
                latest[k] = dict(seq=row.lastrowid,utc=utc,value=value,unit=unit,
                                 raw=raw.hex(),quality=quality)
                due[k] = max(due[k]+PLAN[k][0],time.monotonic()+.14)
        finally:
            try:
                controller.close()
                logging.info('EOT confirmed')
            finally:
                if scanner is not None:
                    scanner.interrupt()
                db.commit()


def serve():
    logging.basicConfig(level=logging.INFO,format='%(message)s')
    cfg = tomllib.loads(Path('/etc/optoberry/config.toml').read_text())
    if not (cfg=={'writes_enabled':False,'allow':[]} or
            cfg=={'writes_enabled':True,'allow':['room_normal']}):
        raise ValueError('invalid permissions')
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig, lambda *_: STOP.set())
    db = database(STATE/'data.sqlite')
    try:
        SOCKET.unlink(missing_ok=True)
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as server:
            server.bind(str(SOCKET))
            SOCKET.chmod(0o600)
            server.listen(1)
            server.setblocking(False)
            for delay in (5,15,45,120,None):
                try:
                    session(db,cfg,server)
                    break
                except (OSError,ValueError):
                    logging.exception('Serial session failed')
                    if STOP.is_set():
                        break
                    if delay is None:
                        raise
                    if STOP.wait(delay):
                        break
                finally:
                    (SOCKET.parent/'wo1c.json').unlink(missing_ok=True)
                    (SOCKET.parent/'latest.json').unlink(missing_ok=True)
                    logging.info('Serial session closed')
    finally:
        db.close()
        SOCKET.unlink(missing_ok=True)


def main(args):
    if args[:1] == ['backup']:
        from backup import main as backup
        backup(args[1:])
    elif args==['serve']:
        import fcntl
        # A restore must never race a running reader.
        lock = os.open('/etc/optoberry/config.toml', os.O_RDONLY)
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        serve()
    elif args==['status']:
        rows = json.loads((SOCKET.parent/'latest.json').read_text())
        for k,r in sorted(rows.items()):
            age = int(time.time())-r['utc']
            quality = r['quality'] if 0<=age<=PLAN[k][0]*2+10 else 'stale'
            print(k,r['value'] if r['value'] is not None else r['raw'],r['unit'],quality,age)
    elif len(args)==3 and args[0]=='room_normal':
        msg = dict(name=args[0],expected=int(args[1]),target=int(args[2]),created=int(time.time()))
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as s:
            s.settimeout(22)
            s.connect(str(SOCKET))
            s.sendall(json.dumps(msg).encode())
            result = s.recv(128).decode() or 'uncertain'
            print(result)
            if result!='verified':
                sys.exit(1)
    else:
        sys.exit('Use status or room_normal CURRENT TARGET')


if __name__=='__main__':
    main(sys.argv[1:])
