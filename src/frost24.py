"""Bounded read-only sampling in unused WO1C reader slots."""
import json
import logging
from pathlib import Path
import time

FLAG = Path('/etc/optoberry/frost24.until')
LIMIT = 86700
MAX_BYTES = 24_000_000
SIZES = {'130B':1, 'B446':1, 'B444':1, 'B423':2, '1375':2, '134B':2,
         **{k:2 for k in ('1371','1372','1373','1374','1376')}}
CONTEXT = ('0480','04C6','0494','0484','048D','0105','0106','0101',
           '16A4','16A0','1A54','0E10','0E12','B410','B411')
SLOW = ('1371','1372','1373','1374','1376')


class Campaign:
    def __init__(self, state, flag=FLAG):
        self.flag = flag
        self.end = int(flag.read_text())
        remaining = self.end - time.time()
        self.deadline = time.monotonic() + min(remaining,LIMIT)
        self.path = state / 'frost24.jsonl'
        self.failed = state / 'frost24.failed'
        self.off = not 0 < remaining <= LIMIT or self.failed.exists()
        self.next = self.cycle = self.index = 0
        self.queue = []

    def stop(self):
        self.off = True
        try:
            self.failed.touch()
        except OSError:
            logging.exception('Cannot record campaign stop')

    def tick(self, controller, latest, now):
        if self.off or now < self.next:
            return
        wall = time.time()
        if (wall >= self.end or now >= self.deadline or not self.flag.is_file()
                or self.failed.exists() or not controller.ready
                or (self.path.exists() and self.path.stat().st_size >= MAX_BYTES)):
            self.off = True
            return
        if not self.queue:
            if now < self.cycle:
                self.next = self.cycle
                return
            self.queue = ['130B','B446','B444','B423','1375']
            if self.index % 2 == 0:
                self.queue.append('134B')
            self.queue.append(SLOW[self.index % len(SLOW)])
            self.index += 1
            self.cycle = now + 12
        if not all(k in latest and latest[k]['quality']=='ok'
                   and 0 <= wall-latest[k]['utc'] <= limit
                   for k,limit in [('0480',15),('16A4',15),('04C6',24),('0494',24)]):
            self.next = now + 1
            return
        key = self.queue.pop(0)
        raw = controller._exchange(1,key,SIZES[key],b'')
        stamp = time.time()
        row = dict(ts=round(stamp,3),address=key,raw=raw.hex(),frame=controller.frame.hex())
        if key == '130B':
            row['context'] = {k:[latest[k]['utc'], latest[k]['value'], latest[k]['quality']]
                              for k in CONTEXT if k in latest}
        with self.path.open('a', encoding='ascii') as f:
            f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
        self.next = time.monotonic() + (0.15 if key=='130B' else 0.60)
