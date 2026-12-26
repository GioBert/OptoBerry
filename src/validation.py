"""Bounded WO1C validation. Only the existing serial owner may call tick."""
import json
import logging
from pathlib import Path
import time

FAST = {'1800': 2, '1280': 8, 'B404': 3, 'B407': 3, 'B408': 3,
        'B434': 3, 'B40B': 3}
SLOTS = {f'{i:04X}': 3 for i in range(0x9318, 0x9350)}
CONTEXT = ('0480','0494','04C6','0101','0105','0106','010D','0E10',
           '0E12','0E1B','011E','B410','B411','1A54','16A0','16A4')
REVISION = bytes.fromhex('204d041a0000044e')
FLAG = Path('/etc/optoberry/validation.until')


# Second profile, in first-pass order. Length in bytes, minimum period in seconds.
EXTRA = {
    '160D': (3, 120), '1180': (10, 30), '1185': (10, 30),
    'B446': (1, 25), '03C1': (1, 25), '0671': (2, 30), '01C3': (3, 60),
    **{k: (2, 21600) for k in ('1620','1622','1624','1626','1628')},
    '03C3': (1, 120), '0582': (4, 21600), '0502': (4, 21600), '0A06': (3, 900),
}
EXTRA_CONTEXT = ('0480','0494','04C6','0484','048D','0101','0105','010D',
                 '16A4','1A54','0580','2000','2001','6000')


class Trial:
    def __init__(self, state, flag=FLAG):
        self.flag = flag
        self.end = int(flag.read_text())
        self.path = state / f'validation-{self.end}.jsonl'
        self.failed = state / f'validation-{self.end}.failed'
        remaining = self.end - time.time()
        self.deadline = time.monotonic() + min(remaining, 86400)
        self.off = not 0 < remaining <= 86400 or self.failed.exists()
        self.next = 0
        self.confirmed = False
        self.index = 0
        self.slots = list(SLOTS)
        self.last = 0
        self.extra_flag = flag.with_name('validation2.enabled')
        self.extra_path = state / f'validation2-{self.end}.jsonl'
        self.extra_failed = self.extra_path.with_suffix('.failed')
        self.extra = self.extra_flag.is_file() and not self.extra_failed.exists()
        self.due = dict.fromkeys(EXTRA, 0)
        self.extra_next = 0
        if self.path.is_file():
            with self.path.open('rb') as fp:
                seen = {json.loads(line)['address'] for _, line in zip(range(100), fp)}
            self.slots = [k for k in SLOTS if k not in seen]

    def secondary(self, controller, latest, now):
        if not self.extra_flag.is_file() or (
                self.extra_path.exists() and self.extra_path.stat().st_size >= 16000000):
            self.extra = False
            return
        addr = min(self.due, key=self.due.get)
        if self.due[addr] > now:
            return
        size, period = EXTRA[addr]
        data = controller._exchange(1, addr, size, b'')
        row = dict(ts=time.time(), address=addr, raw=data.hex(), frame=controller.frame.hex(),
                   context={k:[latest[k]['utc'], latest[k]['value']]
                            for k in EXTRA_CONTEXT if k in latest})
        with self.extra_path.open('a', encoding='ascii') as fp:
            fp.write(json.dumps(row, separators=(',',':'), allow_nan=False)+'\n')
        self.due[addr] = time.monotonic() + period
        self.extra_next = time.monotonic() + 1.5

    def stop(self):
        self.off = True
        try:
            self.failed.touch()
        except OSError:
            logging.exception('Validation marker unavailable')

    def tick(self, controller, latest, now):
        if self.off or (now < self.next and not self.extra):
            return
        if (time.time() >= self.end or now >= self.deadline or
                not self.flag.is_file() or not controller.ready or
                (self.path.exists() and self.path.stat().st_size >= 16000000)):
            self.off = True
            return
        if not all(k in latest and 0 <= time.time()-latest[k]['utc'] <= 18
                   for k in ('0480','16A4')):
            return
        if now < self.next:
            if self.confirmed and self.extra and now >= self.extra_next and self.next-now > .45:
                try:
                    self.secondary(controller, latest, now)
                except (OSError, ValueError, TypeError, KeyError):
                    self.extra = False
                    logging.exception('Secondary validation disabled')
                    try:
                        self.extra_failed.touch()
                    except OSError:
                        logging.exception('Secondary marker unavailable')
            return
        self.next = now + 1
        if not self.confirmed:
            if controller._exchange(1, '00F8', 8, b'') != REVISION:
                self.stop()
                logging.warning('Validation stopped: unexpected revision')
                return
            self.confirmed = True
            return
        if self.slots and self.index >= len(FAST) and self.index % 3 != 0:
            addr = self.slots.pop(0)
            size = SLOTS[addr]
        else:
            addr = tuple(FAST)[self.last % len(FAST)]
            self.last += 1
            size = FAST[addr]
        raw = controller._exchange(1, addr, size, b'')
        stamp = time.time()
        row = dict(ts=stamp, address=addr, raw=raw.hex(), frame=controller.frame.hex(),
                   context={k:[latest[k]['utc'], latest[k]['value']]
                            for k in CONTEXT if k in latest})
        with self.path.open('a', encoding='ascii') as fp:
            fp.write(json.dumps(row, separators=(',',':'), allow_nan=False)+'\n')
        self.index += 1
        self.next = time.monotonic() + (0.8 if self.slots else 5)
