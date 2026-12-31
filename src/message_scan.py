"""Low-priority WO1C history scans. Always use the existing serial owner."""
import json
import logging
import time
from uuid import uuid4
from wo1c_live import REVISION

from message_log import SOURCES, captured_slot, changes, display_batch, verified_snapshot

HEAD = 4
DEPTH = 30
CHECK = 30
FULL = 300
RECHECK = (29, 3, 2, 1, 0)



class Scanner:
    def __init__(self, db):
        self.db = db
        self.frames = []
        self.previous = None
        self.signature = None
        self.next = self.full = self.probe = 0
        self.guard = 0
        self.failures = 0
        row = db.execute("""SELECT entries FROM message_display_v1
            WHERE entries LIKE '{%' AND entries NOT LIKE '%"partial":true%'
            ORDER BY acquired DESC, rowid DESC LIMIT 1""").fetchone()
        if row:
            try:
                data = json.loads(row[0])
                verified_snapshot(data)
                self.previous = data['frames']
            except (TypeError, ValueError, KeyError):
                logging.warning('Cannot compare previous A801 capture')

    def save(self, partial=False):
        data = dict(revision=REVISION.hex(), frames=self.frames)
        if partial:
            data['partial'] = True
        display_batch(self.db, f'a801-{time.time_ns():020d}-{uuid4().hex}', self.frames[-1][0], data)
        self.frames = []
        self.guard = 0

    def interrupt(self):
        if self.frames:
            self.save(partial=True)

    def retry(self, now):
        self.interrupt()
        self.failures += 1
        self.full = 0
        self.next = now + min(30, 2**min(5,self.failures))
        logging.warning('A801 unstable or interrupted, coverage uncertain')

    def tick(self, controller, latest, now, deadline):
        # No waiting for a slot. The ordinary scheduler owns the next deadline.
        if (now < self.next or not controller.ready or deadline-now < .75
                or now-controller.last < .14 or not all(k in latest for k in SOURCES)):
            return
        wall = int(time.time())
        if self.frames and (now-self.started > 240 or wall < self.frames[-1][0]):
            self.retry(now)
            return
        signature = tuple(latest[k]['raw'] for k in SOURCES)
        if not self.frames:
            if now < self.probe and now < self.full and signature == self.signature:
                return
            self.force = now >= self.full or signature != self.signature
            self.signature = signature
            self.started = now
        index = len(self.frames) if len(self.frames)<DEPTH else RECHECK[self.guard]
        self.next = now + .30
        frame = controller.history_slot(index)
        pair = [int(time.time()),frame.hex()]
        if pair[0]<wall:
            self.retry(now)
            return
        if len(self.frames)<DEPTH:
            self.frames.append(pair)
            if (len(self.frames)==HEAD and not self.force and self.previous
                    and self.same(self.frames,self.previous[:HEAD])):
                self.frames = []
                self.probe = now + CHECK
            return
        if self.frames[index][1] != pair[1]:
            self.retry(now)
            if index==0:
                # The changed newest entry is also the first sample of the retry.
                self.frames = [pair]
                self.force = True
                self.started = now
            return
        self.guard += 1
        if self.guard != len(RECHECK):
            return
        self.failures = 0
        self.probe, self.full = now + CHECK, now + FULL
        if self.previous and self.same(self.frames,self.previous):
            self.frames = []
            self.guard = 0
            return
        if self.previous:
            def slots(pairs):
                return [captured_slot(bytes.fromhex(f)) for _, f in pairs]
            if changes(slots(self.previous),slots(self.frames))[0]=='uncertain':
                logging.warning('A801 ambiguous overlap or rotation, coverage uncertain')
        current = self.frames
        self.save()
        self.previous = current

    @staticmethod
    def same(a,b):
        return [r[1] for r in a] == [r[1] for r in b]
