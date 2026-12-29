"""Optional read-only HC1 targets and raw circulation programme for WO1C."""
import json
import re
from wo1c_plus import Extension, fresh, FIELDS
import time
from pathlib import Path

RUNTIME = Path('/run/optoberry/wo1c.json')
REVISION = bytes.fromhex('204d041a0000044e')
GROUP = [('1280', 8), ('1800', 2), ('1180', 10)]


PREFERENCES = {'7001': 1, 'B200': 6, 'B280': 42}
LANGUAGES = 'DE BG CS DA EN ES ET FR HR IT LV LT HU NL PL RU RO SL FI SV TR'.split()
PREFERENCE_PERIOD = 900
PREFERENCE_TTL = 2 * PREFERENCE_PERIOD


def preference(key, raw):
    if key not in PREFERENCES or not isinstance(raw, bytes) or len(raw) != PREFERENCES[key]:
        return None
    if key == '7001':
        return LANGUAGES[raw[0]] if raw[0] < len(LANGUAGES) else None
    if key == 'B200':
        return 'CF'[raw[3]] if raw[3] < 2 else None
    try:
        name = raw[2:].decode('utf-16-le').rstrip(chr(0))
    except UnicodeError:
        return None
    return name if name.strip() and name.isprintable() else None


def preference_samples(data, now):
    result = {}
    if isinstance(data, dict):
        for key in PREFERENCES:
            row = data.get(key)
            if not isinstance(row, list) or len(row) != 2:
                continue
            stamp, value = row
            if type(stamp) is not int or not 0 <= now-stamp <= PREFERENCE_TTL or not isinstance(value, str):
                continue
            if (key == '7001' and value in LANGUAGES or key == 'B200' and value in ('C','F')
                    or key == 'B280' and 0 < len(value) <= 20 and value.strip() and value.isprintable()):
                result[key] = row
    return result


def targets(group):
    ts, block = group['1280']
    values = {}
    for key, offset, check, start in [('flow',4,'1800',0), ('room',2,'1180',4)]:
        other, data = group[check]
        raw = block[offset:offset+2]
        n = int.from_bytes(raw, 'little', signed=True)
        if abs(ts-other)<=15 and raw==data[start:start+2] and 0<n<1000:
            values[key] = n/10
    return {'at':ts, **values} if values else {}


def validated(data, now, *, mqtt=False):
    result = {}
    if not isinstance(data, dict):
        return result
    at = data.get('at')
    if type(at) is int and 0<=now-at<=120:
        for key in ('flow','room'):
            x = data.get(key)
            if type(x) in (float,int) and 0<x<100:
                result.update(at=at)
                result[key] = x
    delta = data.get('delta')
    if 'flow' in result and type(delta) in (float,int) and -100<delta<100:
        result['delta'] = delta
    if mqtt:
        # Keep separate confirmation clocks. Never reuse a previous delta.
        cache = data.get('confirmed')
        for key in ('flow', 'room'):
            reused = key not in result
            stamp = at
            if reused:
                pair = cache.get(key) if isinstance(cache, dict) else None
                if not isinstance(pair, list) or len(pair) != 2:
                    continue
                stamp, value = pair
                if (type(stamp) is not int or not 0 <= now-stamp <= 120
                        or type(value) not in (float, int) or not 0 < value < 100):
                    continue
                result[key] = value
            result[key+'_info'] = dict(confirmed_at=stamp, age_s=int(now-stamp), reused=reused)
        if 'flow' in result or 'room' in result:
            result['at'] = min(result[k+'_info']['confirmed_at'] for k in ('flow','room') if k in result)
    at, week = data.get('week_at'), data.get('week')
    if (type(at) is int and 0<=now-at<=90000 and isinstance(week,list)
            and len(week)==7 and all(isinstance(day,str) and re.fullmatch('[0-9a-f]{48}',day) for day in week)):
        result.update(week_at=at,week=week)
    fields=fresh(data.get('extra'),now)
    if fields:
        result['extra']=fields
    return result


def read(now, path=RUNTIME, *, mqtt=False, preferences=False):
    try:
        data = json.loads(path.read_bytes())
        result = validated(data, now, mqtt=mqtt)
        if preferences and not mqtt and isinstance(data, dict):
            samples = preference_samples(data.get('preferences'), now)
            if samples:
                result['preferences'] = samples
        return result
    except (OSError,ValueError,TypeError):
        return {}


class Monitor:
    def __init__(self, path=RUNTIME, *, extended=False, db=None, preferences=False):
        self.ext=Extension(db) if extended else None
        self.path = path
        self.confirmed = False
        self.next = self.round = self.week = 0
        self.group = {}
        self.slots = []
        self.state = {}
        self.saved_payload = None
        self.preference_due = dict.fromkeys(PREFERENCES, 0) if preferences else {}

    def take_preference(self, controller, now):
        key = min(self.preference_due, key=self.preference_due.get)
        self.preference_due[key] = now + PREFERENCE_PERIOD
        samples = self.state.setdefault('preferences', {})
        samples.pop(key, None)
        try:
            value = preference(key, controller._exchange(1, key, PREFERENCES[key], b''))
        except (ValueError, OSError):
            # Leave other monitor tasks enabled. Do not retry in a tight loop.
            value = None
        if value is not None:
            samples[key] = [int(time.time()), value]
        self.save()

    def save(self):
        payload = json.dumps(self.state, separators=(',', ':'))
        # This runtime file has a single writer. Every changed timestamp
        # and every invalidation must still reach the panel.
        if payload == self.saved_payload and self.path.is_file():
            return
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(payload, encoding='ascii')
        tmp.chmod(0o640)
        tmp.replace(self.path)
        self.saved_payload = payload

    def tick(self, controller, latest, now):
        if now < self.next or not controller.ready:
            return
        if not all(k in latest and 0<=time.time()-latest[k]['utc']<=18 for k in ('0480','16A4')):
            return
        self.next = now + 1
        if not self.confirmed:
            if controller._exchange(1,'00F8',8,b'') != REVISION:
                raise ValueError('unsupported revision')
            self.confirmed = True
        elif self.group or now >= self.round:
            key,size = GROUP[len(self.group)]
            raw = controller._exchange(1,key,size,b'')
            self.group[key] = (int(time.time()),raw)
            if self.ext and key=='1280':
                self.target_frame=controller.frame
            if self.ext and key=='1180':
                self.ext.record(key,raw,self.group[key][0],controller.frame)
                self.state['extra']=self.ext.fields
            if len(self.group)==len(GROUP):
                for k in ('at','flow','room','delta'):
                    self.state.pop(k,None)
                confirmed = targets(self.group)
                self.state.update(confirmed)
                for field in ('flow', 'room'):
                    if field in confirmed:
                        self.state.setdefault('confirmed', {})[field] = [confirmed['at'], confirmed[field]]
                measured = latest.get('0105', {})
                if ('flow' in self.state and measured.get('quality') in ('ok','status:0')
                        and abs(measured['utc']-self.state['at'])<=15
                        and isinstance(measured.get('value'),(int,float))):
                    self.state['delta'] = round(measured['value']-self.state['flow'],1)
                if self.ext and 'flow' in self.state:
                    self.ext.history('1280',self.state['at'],self.group['1280'][1],
                                     self.state['flow'],self.target_frame)
                self.group.clear()
                self.round = now + (45 if len(confirmed) == 3 else 10)
                self.save()
        elif self.preference_due and min(self.preference_due.values()) <= now:
            self.take_preference(controller, now)
        elif self.ext and self.ext.take(controller,now,now>=self.week,time.time):
            self.state['extra']=self.ext.fields
            self.save()
        elif now >= self.week:
            key = f'{0x9318+len(self.slots):04X}'
            self.slots.append(controller._exchange(1,key,3,b'').hex())
            if len(self.slots)==56:
                week = [''.join(self.slots[i:i+8]) for i in range(0,56,8)]
                self.state.update(week=week,week_at=int(time.time()))
                self.slots.clear()
                self.week = now + 86400
                self.save()


def demo(now):
    values=[7.4,3,0,50,5.6,26.8,5.7,5.0,0,180,326,2181,3134,2362]
    return dict(extra={k:[now,x] for k,x in zip(FIELDS,values)},at=now, flow=35.5, room=21.0, week_at=now-now%3600,
                week=['00c003000002000002'+'000000'*5]+['30500388b003'+'000000'*6]*4+['38b003'+'000000'*7]*2)



def day_attributes(day):
    def hhmm(x):
        return f'{x >> 3:02d}:{(x & 7) * 10:02d}'
    periods = []
    uncertain = []
    if not isinstance(day, str) or not re.fullmatch('[a-fA-F0-9]{48}', day):
        raise ValueError('invalid circulation day')
    raw = bytes.fromhex(day)
    # Event 7543. Only this entire pattern is backed by the commissioning report.
    if raw == bytes.fromhex('00c003000002000002' + '000000' * 5):
        return dict(raw=day, provisional=['00:00-24:00 [3]'], unresolved=[])
    for i in range(0,24,3):
        a,b,mode = raw[i:i+3]
        if a==b==mode==0:
            continue
        if a<b<=192 and (a&7)<6 and (b&7)<6:
            periods.append(f'{hhmm(a)}-{hhmm(b)} [{mode}]')
        else:
            uncertain.append(i//3+1)
    return dict(raw=day, provisional=periods, unresolved=uncertain)
