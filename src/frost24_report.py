"""Summarize private captures offline. Never open a serial device."""
import collections
import hashlib
import json
from pathlib import Path
import statistics
import time
from frost24 import SIZES, FLAG
from protocol import parse


def summarize(path, end, now):
    counts = collections.Counter()
    phases = collections.Counter()
    flags = collections.Counter()
    pairs = collections.Counter()
    values = collections.defaultdict(list)
    events = []
    transitions = []
    intervals = []
    skews = []
    invalid = 0
    candidate = pending = previous = last = first = None
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for line in f:
            digest.update(line)
            try:
                r = json.loads(line)
                k, ts = r['address'], float(r['ts'])
                raw = parse(bytes.fromhex(r['frame']),1,k,SIZES[k])
                if raw.hex()!=r['raw'] or not end-86700 <= ts <= end+5 or (last and ts < last):
                    raise ValueError('inconsistent record')
            except (KeyError,ValueError,TypeError):
                invalid += 1
                candidate = pending = None
                continue
            first = first or ts
            last = ts
            counts[k] += 1
            if k=='130B':
                phase=raw[0]
                phases[phase]+=1
                if previous:
                    intervals.append(ts-previous[0])
                if not previous or previous[1]!=phase or ts-previous[0]>30:
                    transitions.append([ts,phase])
                previous=(ts,phase)
                pending=(ts,phase,r.get('context',{}))
            elif k=='B446':
                flag=raw[0]
                flags[flag]+=1
                if not pending:
                    candidate=None
                    continue
                t,phase,context=pending
                pending=None
                skews.append(ts-t)
                if ts-t>5 or phase>6 or flag>1:
                    candidate=None
                    continue
                pairs[f'{phase}/{flag}']+=1
                if phase!=6 or flag!=1:
                    candidate=None
                    continue
                if not candidate or t-candidate['last']>30:
                    candidate=dict(start=t,last=t,samples=0,buffer_on=0,buffer_valid=0,delta_min=None)
                    events.append(candidate)
                candidate['last']=t
                candidate['samples']+=1
                def fresh(key):
                    stamp,v,q=context.get(key,[0,None,None])
                    return v if q=='ok' and 0<=t-stamp<=20 else None
                buffer=fresh('04C6')
                if buffer in (0,1):
                    candidate['buffer_valid']+=1
                    candidate['buffer_on']+=int(buffer)
                a,b=fresh('0105'),fresh('0106')
                if a is not None and b is not None:
                    d=round(a-b,1)
                    if candidate['delta_min'] is None or d<candidate['delta_min']:
                        candidate['delta_min']=d
            elif k=='B423':
                if raw[1]==0 and raw[0]<=100:
                    values[k].append(raw[0])
                else:
                    counts['invalid_B423']+=1
            elif k=='134B':
                values[k].append(raw[0])
            else:
                values[k].append(int.from_bytes(raw,'little'))
    return dict(first=first,last=last,until=end,expired=now>=end,
                span_s=round(last-first,2) if last else 0,
                sha256=digest.hexdigest(),invalid=invalid,counts=dict(counts),
                phase_counts=dict(phases),output_counts=dict(flags),pairs=dict(pairs),
                pair_skew_over_5s=sum(x>5 for x in skews),
                median_interval_s=round(statistics.median(intervals),2) if intervals else None,
                max_interval_s=round(max(intervals),2) if intervals else None,
                gaps_over_30s=sum(x>30 for x in intervals),
                ranges={k:[min(v),max(v)] for k,v in values.items()},
                transitions=transitions,episodes=events,
                repeated_concordance=sum(e['samples']>=2 for e in events))


if __name__=='__main__':
    source=Path('/var/lib/optoberry/frost24.jsonl')
    end=int(FLAG.read_text())
    now=time.time()
    report=summarize(source,end,now)
    if now>=end and source.stat().st_size:
        tmp=source.with_suffix('.report.tmp')
        tmp.write_text(json.dumps(report,indent=2))
        tmp.chmod(0o600)
        tmp.replace(source.with_suffix('.report.json'))
    print(json.dumps({k:v for k,v in report.items() if k not in ('episodes','transitions','sha256')}))
