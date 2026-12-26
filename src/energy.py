"""Bounded read-only energy analysis. No hardware access."""
from collections import defaultdict
from statistics import median
from balance import Balance, EXTRA, power

KEYS = ('0480','16A4','010D','0488','0489','6000','0105','0101','0494')


def samples(db, start, end):
    # Release the WAL reader between chunks. Discard overlapping clock epochs.
    high = 0
    sql = """SELECT seq,utc,address,value,quality FROM samples INDEXED BY sample_time
             WHERE utc>=? AND utc<? AND address IN (?,?,?,?,?,?,?,?,?,?,?,?)
             ORDER BY utc"""
    for lo in range(start, end, 900):
        for seq, ts, key, value, quality in db.execute(sql, (lo, min(end, lo+900), *KEYS,*EXTRA)).fetchall():
            if seq <= high:
                yield ts, None, None
                continue
            high = seq
            yield ts, key, value if quality == 'ok' else None


def analyze(rows, start, end):
    meter = Balance()
    recent = {}
    points = {}
    cycles = []
    current = prev = None
    clock = False
    anchor = None
    drops = []
    totals = defaultdict(float)
    step = (end-start+287)//288

    def get(key, age=15):
        stamp, v = recent.get(key, (0, None))
        return v if 0 <= t-stamp <= age else None

    for t, key, value in rows:
        if key is None:
            meter.push(t,None)
            recent.clear()
            current = prev = None
            clock = True
            continue
        recent[key] = (t, value)
        if key != '0494':
            continue
        meter.push(t,recent)
        comp = get('0480', 8)
        if value not in (0, 1) or comp not in (0, 1):
            current = prev = None
            continue
        mode = 'water' if comp and value else 'heat' if comp else 'off'
        temp, watts = get('010D'), power(get('16A4', 8))
        if watts is not None and watts < 0:
            watts = None
        stage = (get('0488'), get('0489'))
        aux = True if 1 in stage else False if stage == (0, 0) else None
        idx = (t-start)//step
        point = points.setdefault(idx, [start+idx*step, None, None, None, 0])
        if temp is not None:
            point[1] = temp if point[1] is None else min(point[1], temp)
            point[2] = temp if point[2] is None else max(point[2], temp)
        point[3] = get('6000', 90)
        dt = t-prev[0] if prev else 0
        linked = 0 < dt <= 15
        if not linked:
            current = None
        else:
            totals['covered'] += dt
            if prev[3] is not None and aux is not None:
                totals['auxKnown'] += dt
                if prev[3] and aux:
                    totals['aux'] += dt
            if prev[1] == mode and comp:
                totals[mode] += dt
                if watts is not None and prev[2] is not None:
                    wh = (watts+prev[2])*dt/7200
                    totals[mode+'Wh'] += wh
                    totals[mode+'Measured'] += dt
                    if current:
                        current['wh'] += wh
                        current['measured'] += dt
                if mode == 'heat':
                    for field, address, age in [('flow','0105',15),('outside','0101',45)]:
                        v = get(address, age)
                        if v is not None:
                            totals[field] += v*dt
                            totals[field+'Time'] += dt
        if not linked or mode == 'water' or temp is None:
            anchor = None
        if mode != 'water' and temp is not None:
            if anchor is None:
                anchor = t, temp
            elif t-anchor[0] >= 1800:
                drops.append((anchor[1]-temp,anchor[0]))
                anchor = t, temp
        if mode == 'water':
            point[4] = 1
            if current is None:
                current = dict(start=t, first=temp, minimum=temp, wh=0, measured=0,
                               left=linked, complete=False, peak=None)
                cycles.append(current)
            current.update(end=t, last=temp)
            if temp is not None:
                current['minimum'] = min(temp, current['minimum'] if current['minimum'] is not None else temp)
            if watts is not None:
                current['peak'] = max(watts, current['peak'] or 0)
        elif current:
            current['complete'] = current['left'] and current['end'] > current['start']
            current = None
        prev = t, mode, watts, aux
    return dict(balance=meter.summary(end-start), start=start, end=end, step=step, totals=dict(totals), clock=clock,
                cooling=dict(windows=len(drops), peak=max(drops), typical=median(d for d,_ in drops)) if drops else None,
                cycles=cycles[-60:][::-1], count=len(cycles),
                complete=sum(c['complete'] for c in cycles), points=list(points.values()))


def report(db, hours, now):
    if hours not in (6, 24):
        raise ValueError('unsupported period')
    start = now-hours*3600
    return analyze(samples(db, start, now), start, now)


def demo(hours, now):
    start = now-hours*3600
    def rows():
        for t in range(start, now, 10):
            i = (t-start)%14400
            if 2800 < i < 3450:
                continue
            temp = 51-6*min(i/9500,1)+6*max(0,min((i-9500)/1800,1))
            yield t,'0106',30
            yield t,'04C6',int(7100<i<7280)
            yield t,'16A0',4800
            for k, v in zip(KEYS, [int(i>6000),2400 if 9500<=i<11300 else 910 if i>6000 else 0,round(temp,1),
                                   0,0,50,34,6,int(9500<=i<11300)]):
                yield t,k,v
    return analyze(rows(), start, now)
