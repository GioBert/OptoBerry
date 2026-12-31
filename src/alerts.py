"""WO1C 204D. Observe message bits independently of the last stored code."""
from collections import deque

from message_log import BLOCKS, GUIDES, archive, memory, display_history
AA = ('0700', 170)
# Only mappings corroborated by the controller display belong here.
CATALOG = {('0700',44): ('attention','Temperatura gas aspirazione reversibile · verifica sul display','Reversible suction gas temperature · check display'), AA: ('warning', 'Sbrinamento interrotto', 'Defrost interrupted')}
LEVELS = ('info', 'attention', 'warning', 'lockout')


def describe(key):
    level, it, en = CATALOG.get(key, ('attention', 'Messaggio da verificare', 'Check controller message'))
    return dict(level=level, it=it, en=en, source=key[0], code=f'{key[1]:02X}')


def bits(address, raw):
    data = bytes.fromhex(raw)
    if len(data) != 32:
        raise ValueError('invalid block')
    return {(address, i*8+j) for i, b in enumerate(data) if b
            for j in range(8) if b & (1 << j)}


def current(rows, now, *, details=False):
    active = set()
    try:
        for k in BLOCKS:
            row = rows[k]
            if not 0 <= now-row['utc'] <= 70 or row.get('quality','raw') != 'raw':
                raise ValueError('invalid sample')
            active.update(bits(k, row['raw']))
    except (ValueError, KeyError, TypeError, AttributeError):
        return dict(level='unknown', count=None, active=None, codes='', it='Dati avvisi assenti',
                    en='Alert data unavailable')
    if not active:
        return dict(level='info', count=0, active=False, codes='none', it='Nessun segnale attivo',
                    en='No active signal')
    items = sorted(map(describe, sorted(active)), key=lambda a: -LEVELS.index(a['level']))
    motor = rows.get('0480', {})
    stopped = (motor.get('value') == 0 and motor.get('quality') == 'ok'
               and isinstance(motor.get('utc'), (int,float)) and 0 <= now-motor['utc'] <= 30)
    result = dict(items[0], stopped=stopped, active=True, count=len(items),
                codes=','.join(a['source']+'-'+a['code'] for a in items[:20]))

    if details:
        result["signals"] = items[:20]
    return result


def timeline(db, now):
    """Bound output for the history socket. Gaps never imply clearance."""
    events = deque(maxlen=80)
    opened, seen = {}, {}
    total = 0
    start = now-86400
    gaps = False
    for k in BLOCKS:
        opened[k] = {}
    stored = deque(maxlen=30)
    previous = None
    clock = False
    count = 0
    # Fold in acquisition order even when the host clock moves backwards.
    rows = db.execute("""SELECT utc,address,raw,quality,seq FROM samples
        WHERE utc>=? AND address IN ('0700','0704','0708','0710')
        ORDER BY seq""",(start,))
    for ts,k,raw,q,seq in rows:
        if ts>now:
            clock = gaps = True
            seen.pop(k,None)
            if k in opened:
                opened[k].clear()
            continue
        backwards = k in seen and ts < seen[k]
        clock |= backwards
        gap = k not in seen or backwards or ts-seen[k] > 45
        gaps |= backwards or ts-seen.get(k,start)>45
        if k == '0710':
            if gap or previous != (raw,q):
                item = memory(ts,raw or b'',q,seq)
                item['partial'] = gap
                stored.append(item)
                count += 1
            previous = (raw,q)
            seen[k] = ts
            continue
        if q!='raw' or not isinstance(raw,bytes) or len(raw)!=32:
            gaps = True
            opened[k].clear()
            seen.pop(k,None)
            continue
        keys = bits(k,raw.hex())
        if gap:
            opened[k].clear()
        prior = seen.get(k)
        seen[k] = ts
        for key in opened[k].keys()-keys:
            opened[k].pop(key).update(end=ts, state='ended',endSeq=seq)
        for key in sorted(keys):
            if key not in opened[k]:
                event = dict(describe(key), start=ts, seq=seq, before=None if gap else prior,
                             partial=gap, state='gap', end=None)
                events.append(event)
                opened[k][key] = event
                total += 1
            opened[k][key]['last'] = ts
    for k in BLOCKS:
        if now-seen.get(k,start) > 45:
            gaps = True
        else:
            for event in opened[k].values():
                event['state'] = 'active'
    # Match a measured restart only to the last completed AA before the next AA.
    until = now
    for event in reversed(events):
        if (event['source'],event['code']) != ('0700','AA'):
            continue
        if event['end'] and not clock:
            restart = verified_restart(db, event['start'], event['end'], until)
            if restart:
                event['restart'] = restart
        until = event['start']
    for event in events:
        event['markers'] = [r['seq'] for r in stored if not r['partial'] and
            r['wall'] and r['code']==event['code'] and event['source']=='0700'
            and event['seq']<r['seq']<event.get('endSeq',float('inf'))
            and event['start']<=r['acquired']<=event['last']+30]
    return dict(memoryGap=now-seen.get('0710',start)>45,events=list(reversed(events)), truncated=total>len(events), gaps=gaps, now=now,
                clock=clock, stored=list(reversed(stored)), storedTruncated=count>len(stored),
                native=display_history(db), archive=archive(db), guides=list(GUIDES.values()))


def discovery():
    docs = {}
    for field, label in [('active','Segnalazione attiva'), ('level','Livello avviso'),
                         ('it','Descrizione avviso'), ('codes','Codici attivi')]:
        domain = 'binary_sensor' if field == 'active' else 'sensor'
        slug = 'alert_'+field
        path = 'value_json.alert.'+field
        expr = "('ON' if value_json.alert.active else 'OFF')" if field == 'active' else path
        cfg = dict(name=label, unique_id='optoberry_204d_'+slug,
                   default_entity_id=domain+'.vitocal_'+slug,
                   state_topic='optoberry/v1/state', expire_after=45,
                   availability_mode='all',
                   availability=[dict(topic='optoberry/v1/availability'),
                                 dict(topic='optoberry/v1/state', value_template=(
                                     "{{ 'online' if value_json.alert is defined and "
                                     "value_json.alert.active is not none else 'offline' }}"))],
                   value_template="{{ "+expr+" if value_json.alert is defined and value_json.alert.active is not none else 'None' }}",
                   device=dict(identifiers=['optoberry_204d'], name='Vitocal'))
        docs['homeassistant/'+domain+'/optoberry/'+slug+'/config'] = cfg
    return docs

def verified_restart(db, start, end, until):
    """Require a recorded stop, then two powered samples after signal clearance."""
    stopped = False
    power = first = previous = None
    for ts,k,v in db.execute("""SELECT utc,address,value FROM samples
        WHERE utc>=? AND utc<? AND address IN ('0480','16A4') AND quality='ok'
        ORDER BY utc,seq""", (start,until)):
        if k == '16A4':
            power = ts if v and v > 0 else None
        elif v == 0:
            stopped = True
            first = previous = None
        elif v == 1 and stopped and ts >= end and power is not None and ts-power <= 15:
            if previous is not None and 0 < ts-previous <= 15:
                return first
            previous = first = ts
    return None
