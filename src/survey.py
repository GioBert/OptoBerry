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


EXTENDED = Path('/etc/optoberry/wo1c.enabled')
# WO1C CU401B_S. Addresses are slot indices, not byte offsets.
# Circulation stays with Monitor. No verified weekly address for quiet hours.
PROGRAMS = {'hc': 0x9200, 'hc2': 0x9238, 'hc3': 0x9270, 'buffer': 0x92A8,
            'dhw': 0x92E0, 'electric': 0x9350, 'vent': 0x93C0, 'cool': 0x93F8}
FIELDS = {
    '7000': 'Schema impianto|System layout', '7044': 'Kit miscelatore|Mixer kit',
    '7200': 'Tipo di accumulo|Buffer type', '7100': 'Raffrescamento|Cooling',
    '7D00': 'Consenso ventilazione|Ventilation permission',
    'B005': 'Programma ventilazione|Ventilation program',
    'B001': 'Programma CR2 · codice|HC2 program code',
    'B002': 'Programma CR3 · codice|HC3 program code',
    '3000': 'CR2 · temperatura normale|HC2 normal target',
    '3001': 'CR2 · temperatura ridotta|HC2 reduced target',
    '4000': 'CR3 · temperatura normale|HC3 normal target',
    '4001': 'CR3 · temperatura ridotta|HC3 reduced target',
}


def extend(data):
    for item in data.values():
        item.pop('slots', None)
        item.pop('supplemental', None)
    for service, base in PROGRAMS.items():
        for day in range(7):
            key = f'{base+day*8:04X}'
            if key not in data or 'size' not in data[key]:
                data[key] = dict(size=24, day=day, program=service, grade='C',
                                 source='WO1C', name=f'{service} {day+1}', slots=True)
    for key, name in FIELDS.items():
        if key in data and 'size' in data[key]:
            continue
        temperature = key.startswith(('3', '4'))
        data[key] = dict(size=2 if temperature else 1, name=name, source='WO1C',
                         grade='B', unit='°C' if temperature else '',
                         scale=10 if temperature else 1, supplemental=True)
    return data


def catalog():
    data = json.loads(CORE.read_bytes())
    if SITE.exists():
        data.update(json.loads(SITE.read_bytes()))
        sizes = {k: v['size'] for k, v in data.items() if 'size' in v}
        if hashlib.sha256(json.dumps(sizes, sort_keys=True).encode()).hexdigest() != PROFILE:
            raise ValueError('unsupported WO1C profile')
        return extend(data)
    return extend(data) if EXTENDED.is_file() else data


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
        # Read the original snapshot first. Extend it only after a complete sweep.
        self.more = []
        self.extra = {}
        for k, v in entries.items():
            if k in PLAN or 'size' not in v:
                continue
            if v.get('slots') and v.get('program') in PROGRAMS:
                self.more.extend((k, f'{int(k,16)+i:04X}', 3) for i in range(8))
            elif v.get('supplemental') and k in FIELDS:
                self.more.append((k, k, v['size']))
            else:
                self.extra[k] = v['size']
        self.collecting = False
        self.base = PLAN.keys() & entries.keys()
        self.pending = []
        self.next = 0
        save(self.public, self.archive)

    def tick(self, controller, latest, now):
        if now < self.next or not controller.ready:
            return
        self.next = now + .65
        stamp = int(time.time())
        if not self.pending:
            if stamp < self.after or not all(k in latest and latest[k]['quality']=='ok'
                    and 0 <= stamp-latest[k]['utc'] <= 130 for k in self.base):
                return
            save(self.marker, stamp)
            self.after = stamp + 86400
            if ('9200' in self.extra or self.more) and controller._exchange(1, '00F8', 8, b'') != bytes.fromhex('204d041a0000044e'):
                logging.warning('Survey skipped: different controller revision')
                return
            self.collecting = False
            self.values = {}
            self.pending = list(self.extra)
            logging.info('Starting read-only survey')
            if self.pending and ('9200' in self.extra or self.more):
                return
        if self.collecting:
            if now > self.deadline:
                self.pending.clear()
                self.collecting = False
                logging.warning('Schedule extension expired')
                self.publish()
                return
            self.supplement(controller)
            return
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
            if self.more:
                self.collecting = True
                self.additions = {}
                self.pending = list(reversed(self.more))
                self.deadline = now + 3600
            else:
                self.publish()

    def publish(self):
        self.archive = [self.values] + self.archive[:29]
        save(self.path, self.archive)
        save(self.public, self.archive)
        logging.info('Survey completed: %d', len(self.values))

    def supplement(self, controller):
        key, address, size = self.pending.pop()
        try:
            if not controller.ready:
                raise ValueError('unidentified controller')
            raw = controller._exchange(1, address, size, b'')
            if len(raw) != size:
                raise ValueError('short schedule response')
        except (OSError, ValueError):
            self.pending.clear()
            self.collecting = False
            logging.warning('Schedule extension incomplete, keeping original survey')
            self.publish()
            return
        record = self.additions.setdefault(key, [int(time.time()), ''])
        record[1] += raw.hex()
        if not self.pending:
            self.collecting = False
            self.values.update(self.additions)
            self.publish()
