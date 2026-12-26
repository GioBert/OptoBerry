"""Maintain a rebuildable local-day balance in RAM. No serial or broker access."""
import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from balance import Balance, point
from energy import samples


def daystart(now):
    return int(datetime.fromtimestamp(now).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())


def compute(db, end, cache):
    start = daystart(end-1)
    meter = Balance()
    last = start
    if cache.get('day') == start and cache.get('method') == 1 and start <= cache['until'] <= end:
        last = cache['until']
        meter.bins = cache['bins']
    recent = {}
    clock = cache.get('clock',False) if last>start else False
    # Warm up both endpoints. Count only segments ending at or beyond the checkpoint.
    for t,k,v in samples(db,max(start,last-40),end):
        if k is None:
            recent.clear()
            clock = True
            meter.push(t,None)
            continue
        recent[k] = t,v
        if k == '0494':
            if t < last:
                meter.prev = point(t,recent)
            else:
                meter.push(t,recent)
    result = meter.summary(end-start)
    result.update(day=start, until=end, clock=clock, last=meter.prev[0] if meter.prev else None)
    if not result['last'] or end-result['last']>30:
        result['mode']='unknown'
    return dict(method=1, day=start, until=end, bins=meter.bins, clock=clock, report=result)


def main():
    path=Path('/run/optoberry-balance/state.json')
    try:
        cache=json.loads(path.read_bytes())
    except (OSError,ValueError):
        cache={}
    db=sqlite3.connect('file:/var/lib/optoberry/data.sqlite?mode=ro', uri=True, timeout=1)
    db.execute('pragma query_only=ON')
    end=int(time.time())-15
    today=daystart(end-1)
    if cache.get('day')!=today:
        previous=compute(db,today,cache)['report']
    else:
        previous=cache.get('previous')
    state=compute(db,end,cache)
    state['previous']=previous
    db.close()
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,allow_nan=False))
    tmp.chmod(0o640)
    tmp.replace(path)


if __name__=='__main__':
    main()
