"""Read-only WO1C configuration sampling. No client-supplied addresses."""
from pathlib import Path
import hashlib
import json
import logging
import time

from protocol import PLAN

SITE = Path('/etc/optoberry/m1-04.json')
CORE = Path(__file__).with_name('catalog.json')
PROFILE = 'a5b005c349cbb222385d416a554bc506dc69ee1111d634773249daf12b8ac09f'


def catalog():
    data = json.loads(CORE.read_bytes())
    if SITE.exists():
        data.update(json.loads(SITE.read_bytes()))
        sizes = {k: v['size'] for k, v in data.items() if 'size' in v}
        if hashlib.sha256(json.dumps(sizes, sort_keys=True).encode()).hexdigest() != PROFILE:
            raise ValueError('unsupported WO1C profile')
    return data


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(json.dumps(data, separators=(',', ':')).encode())
    tmp.chmod(0o640)
    tmp.replace(path)


class Survey:
    def __init__(self, state, runtime):
        self.path = state / 'surveys.json'
        self.marker = state / 'survey-attempt-04.json'
        self.public = runtime / 'surveys.json'
        self.archive = json.loads(self.path.read_bytes()) if self.path.exists() else []
        self.after = json.loads(self.marker.read_bytes()) + 86400 if self.marker.exists() else 0
        entries = catalog()
        self.extra = {k: v['size'] for k, v in entries.items() if 'size' in v and k not in PLAN}
        self.base = PLAN.keys() & entries.keys()
        self.pending = []
        self.next = 0
        save(self.public, self.archive)

    def tick(self, controller, latest, now):
        if now < self.next:
            return
        self.next = now + .65
        stamp = int(time.time())
        if not self.pending:
            if stamp < self.after or not all(k in latest and latest[k]['quality']=='ok'
                    and 0 <= stamp-latest[k]['utc'] <= 130 for k in self.base):
                return
            save(self.marker, stamp)
            self.after = stamp + 86400
            if '9200' in self.extra and controller._exchange(1, '00F8', 8, b'') != bytes.fromhex('204d041a0000044e'):
                logging.warning('Survey skipped: different controller revision')
                return
            self.values = {}
            self.pending = list(self.extra)
            logging.info('Starting read-only survey')
        if self.pending:
            key = self.pending.pop()
            if not controller.ready:
                raise ValueError('unidentified controller')
            raw = controller._exchange(1, key, self.extra[key], b'')
            self.values[key] = [int(time.time()), raw.hex()]
        if not self.pending:
            for k in self.base:
                r = latest[k]
                if r['quality'] != 'ok' or not 0 <= stamp-r['utc'] <= 130:
                    logging.warning('Survey discarded: stale reading')
                    return
                self.values[k] = [r['utc'], r['raw']]
            self.archive = [self.values] + self.archive[:29]
            save(self.path, self.archive)
            save(self.public, self.archive)
            logging.info('Survey completed: %d', len(self.values))
