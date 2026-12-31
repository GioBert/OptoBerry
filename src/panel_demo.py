"""Synthetic example for offline layout tests only."""
import math
from protocol import PLAN

VALUES = dict(zip(PLAN, [
    1, 46, 1240, 4620, 0,
    35.8, 30.6, 48.2, 1, 1, 0, 0, 0, 0, 0,
    6.4, 22.3, -1.7, 40.2, 67, 5.2,
    6.4, 30.4, None, None, None, None, 2,
    50, 55, 21, 18, 2, 1, 1, None, .7,
    4281, 8050, 10623, 18, 8, 0, 1, 3820, 1200, 930, 440, 3.7, 4.1, 2.8
]))


def value(key, t):
    x = VALUES[key]
    if key in ['0105', '0106', '010D', '0101', '16A0', '16A4']:
        m = t / 60
        shift = {'0106': 2, '010D': 5}.get(key, 0)
        wave = math.sin((m-shift)/6) + .25*math.sin(m/1.7) + .12*math.sin(m*1.35)
        if key.startswith('16'):
            return round(x + wave * 80)
        return round(x + wave * (.4 if key in ('010D', '0101') else 1.5), 1)
    return x


def samples(t):
    rows = {}
    for key, (period, n, kind) in PLAN.items():
        unit = dict(C='°C', h='h', W='W', bar='bar', Hz='Hz', energy='kWh').get(kind, '')
        v = value(key, t)
        raw = {'0710': '2c'+'00'*8, '08E0': '2026010104120000'}.get(key, '00'*n)
        if v is not None:
            scale = 3600 if kind == 'h' else 10 if kind in ('C','bar','energy','index','ratio') else 1
            raw = round(v * scale).to_bytes(n if n != 3 else 2, 'little', signed=v < 0).hex()
            if n == 3:
                raw += '00'
        quality = 'raw' if v is None else 'check_state' if key == '04C1' else 'ok'
        rows[key] = [t-t%period, v, unit, quality, raw]
    return rows


def series(key, hours, now):
    if key=='alerts':
        from alerts import describe
        from message_log import GUIDES, confirmed_episodes
        from datetime import datetime, timezone
        base=now-now%60-1800
        def wall(m):
            return datetime.fromtimestamp(base+m*60,timezone.utc).strftime('%Y-%m-%dT%H:%M')
        native=confirmed_episodes([dict(id=i,source='WO1C',code='2C',wall=wall(m),
                                        state='start' if i%2==0 else 'end')
                                   for i,m in enumerate([1,5,6,9])])
        return dict(now=now, gaps=False, truncated=False, guides=list(GUIDES.values()),
                    stored=[], native=native, archive=None, demo=True,
                    events=[dict(describe(('0700',44)), start=base+75, last=base+525,
                                 end=base+555, state='ended', partial=False,
                                 seq=1,markers=[],before=base+45)])
    if key=='cycles':
        return dict(starts=9,complete=8,seconds=26460,mean=2880,coverage=99.7,end=now)
    start = now - hours*3600
    step = max(PLAN[key][0] if key in PLAN else 60, (now-start)//240)
    points = []
    for t in range(start, now, step):
        v = value(key,t) if key in PLAN else round(
            {'1280':35.5,'B404':26.8,'B434':5.7,'B40B':5}[key]+
            (.7 if key=='B434' else .2)*math.sin(t/300),1)
        points.append([t, v, v, v, 1])
    return dict(start=start, end=now, step=step, points=points)
