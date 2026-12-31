"""Passive diagnostic evidence for WO1C. No serial access."""
from datetime import datetime, timedelta
import json
import re

BLOCKS = ('0700','0704','0708')
SOURCES = BLOCKS + ('0710',)
VERSION = 1
# A general controller code must never be looked up by number alone.
GUIDES = {('WO1C-204D','0700','2C'): dict(
    version=VERSION, controller='WO1C-204D', origin='0700', code='2C',
    category='sensor', confidence='documented-conditional',
    applies='WO1C / reversible suction gas sensor / general message',
    references=['6150133 GB 09/2020 p. 88','5841005 DE 09/2020 p. 93'],
    it=['Temperatura del gas in aspirazione reversibile',
        'Possibile interruzione del circuito della sonda Pt500A.',
        'In riscaldamento la pompa di calore resta in servizio. In raffreddamento il compressore si ferma.',
        'Verifica il testo sul display. Il tecnico può controllare la resistenza della sonda secondo il manuale del modello.'],
    en=['Reversible suction gas temperature',
        'The Pt500A temperature sensor circuit may be open.',
        'Heating remains operational. In cooling mode the compressor stops.',
        'Check the controller message. A technician can check sensor resistance following the model-specific manual.'])}


def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS message_display_v1(
        evidence TEXT PRIMARY KEY, acquired INTEGER, entries TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS evidence_time ON message_display_v1(acquired)")
    db.execute("""CREATE TABLE IF NOT EXISTS message_runs_v1(
        source TEXT, first_seq INTEGER, last_seq INTEGER, first_utc INTEGER,
        last_utc INTEGER, raw BLOB, quality TEXT, boundary TEXT,
        clock_utc INTEGER, clock_raw BLOB, PRIMARY KEY(source,first_seq)) WITHOUT ROWID""")


def record(db, source, seq, ts, raw, quality, clock=None):
    """Same transaction as the sample. Coalesce only contiguous identical reads."""
    if source not in SOURCES:
        return
    prev = db.execute("""SELECT last_seq,last_utc,raw,quality FROM message_runs_v1
        WHERE source=? ORDER BY first_seq DESC LIMIT 1""",(source,)).fetchone()
    boundary = 'initial'
    if prev:
        last, at, data, grade = prev
        if seq <= last:
            return
        boundary = ('clock' if ts < at else 'gap' if ts-at > 45 else 'change')
        if boundary == 'change' and (raw,quality)==(data,grade):
            db.execute("""UPDATE message_runs_v1 SET last_seq=?,last_utc=?
                WHERE source=? AND first_seq=(SELECT max(first_seq) FROM message_runs_v1 WHERE source=?)""",
                (seq,ts,source,source))
            return
    ref = clock if clock and clock.get('quality')=='raw' and 0<=ts-clock['utc']<=130 else {}
    db.execute('INSERT INTO message_runs_v1 VALUES(?,?,?,?,?,?,?,?,?,?)',
               (source,seq,seq,ts,ts,raw,quality,boundary,ref.get('utc'),
                bytes.fromhex(ref['raw']) if ref else None))


def stamp(raw):
    """Controller wall time. Neither time zone nor seconds precision is proven."""
    if len(raw)!=9 or raw[0]==0 or raw[5]>7:
        return None
    digits = (raw[1:5]+raw[6:]).hex()
    try:
        if not digits.isdigit():
            return None
        dt = datetime.strptime(digits,'%Y%m%d%H%M%S')
        if not 2000 <= dt.year < 2100 or dt.strftime('%Y%m%d%H%M%S')!=digits:
            return None
        return dt.isoformat(timespec='minutes')
    except ValueError:
        return None


def memory(ts, raw, quality, seq):
    wall = stamp(raw) if quality=='raw' else None
    return dict(seq=seq, acquired=ts, source='0710',
                code=raw[:1].hex().upper() if raw else '', wall=wall,
                quality='candidate' if wall else 'unverified')


def archive(db):
    """Limited view of earlier evidence. Do not extrapolate a clearance."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='message_runs_v1'").fetchone():
        return None
    rows=[]
    for source in SOURCES:
        for first,last,start,end,raw,q,boundary in db.execute("""
            SELECT first_seq,last_seq,first_utc,last_utc,raw,quality,boundary
            FROM message_runs_v1 WHERE source=? ORDER BY first_seq DESC LIMIT 81""",(source,)):
            good=q=='raw' and len(raw)==(9 if source=='0710' else 32)
            codes=[]
            if good:
                if source=='0710':
                    codes=[f'{raw[0]:02X}'] if raw[0] else []
                else:
                    codes=[f'{i:02X}' for i in range(256) if raw[i//8] & (1<<(i%8))]
            rows.append(dict(source=source,seq=first,lastSeq=last,start=start,last=end,
                             codes=codes,wall=stamp(raw) if good and source=='0710' else None,
                             valid=good,boundary=boundary))
    rows.sort(key=lambda r:r['seq'],reverse=True)
    return dict(runs=rows[:80],truncated=len(rows)>80)


def captured_slot(frame):
    """Offline only. Validate an existing P300 A801 response, never issue RPC."""
    if (len(frame)!=18 or frame[:8]!=bytes.fromhex('06410e0107a80109')
            or sum(frame[2:-1])%256!=frame[-1] or frame[8]>=30):
        raise ValueError('invalid A801 frame')
    raw=frame[8:-1]
    wall=None
    if any(raw[1:]):
        dt=datetime(1970,1,1)+timedelta(seconds=int.from_bytes(raw[1:5],'little'))
        if 2000<=dt.year<2100:
            wall=dt.isoformat(timespec='minutes')
    return dict(slot=raw[0],source='A801',raw=raw.hex(),wall=wall,code=f'{raw[5]:02X}',
                flag=raw[6],suffix=raw[7:].hex(),quality='candidate',state=None)


def changes(previous, snapshot):
    """Compare complete newest-first snapshots, preserving equal occurrences.
    Ambiguous overlap or rotation requires a fresh baseline, never a guessed merge.
    """
    def values(rows):
        if len(rows)!=30 or [r['slot'] for r in rows]!=list(range(30)):
            raise ValueError('incomplete snapshot')
        return [r['raw'][2:] for r in rows]
    new=values(snapshot)
    if previous is None:
        return 'initial',snapshot
    old=values(previous)
    if old==new:
        return 'unchanged',[]
    offsets=[i for i in range(1,30) if new[i:]==old[:-i] and any(int(x,16) for x in new[i:])]
    if len(offsets)!=1:
        return 'uncertain',[]
    return 'overlap',snapshot[:offsets[0]]


def confirmed_episodes(rows):
    """Pair validated events in observation order, never across gaps."""
    seen, opened, result = {}, {}, []
    previous = None
    for r in rows:
        identity=r['id']
        if identity in seen:
            if seen[identity]!=r:
                raise ValueError('conflicting evidence')
            continue
        seen[identity]=r
        if previous is not None and r['wall']<previous:
            opened.clear()
        previous=r['wall']
        key=(r['source'],r['code'])
        if r['state']=='start':
            item=dict(start=r,end=None,minutes=None)
            result.append(item)
            opened[key]=item
        elif r['state']=='end':
            item=opened.pop(key,None)
            if item is None:
                result.append(dict(start=None,end=r,minutes=None))
            else:
                item['end']=r
                span=datetime.fromisoformat(r['wall'])-datetime.fromisoformat(item['start']['wall'])
                if span.total_seconds()>=0:
                    item['minutes']=int(span.total_seconds()//60)
        else:
            opened.clear()
    return result

def verified_snapshot(data, *, partial=False):
    """Only decode the revision and event family checked against the display."""
    if (set(data)!=({'revision','frames','partial'} if partial else {'revision','frames'})
            or (partial and data['partial'] is not True) or data['revision']!='204d041a0000044e'
            or not isinstance(data['frames'],list) or not (1 if partial else 30)<=len(data['frames'])<=30):
        raise ValueError('unsupported snapshot')
    rows=[]
    for i, pair in enumerate(data['frames']):
        if not isinstance(pair,list) or len(pair)!=2:
            raise ValueError('invalid capture')
        at, text=pair
        if (type(at)!=int or not 0<at<2**40 or not re.fullmatch('[0-9a-f]{36}',text)
                or i and at<data['frames'][i-1][0]):
            raise ValueError('invalid capture')
        frame=bytes.fromhex(text)
        r=captured_slot(frame)
        if r['slot']!=i:
            raise ValueError('unordered capture')
        known=(r['code']=='2C' and r['suffix']=='0300' and r['flag'] in (0,1)
               and r['wall'] and int.from_bytes(frame[9:13],'little')%60==0)
        rows.append(dict(id=i+1,source='A801',code=r['code'],wall=r['wall'] or '',
                         state=('start' if r['flag'] else 'end') if known else 'gap'))
    return [] if partial else rows[::-1]


def batch_payload(evidence, acquired, rows):
    if (not isinstance(evidence,str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}',evidence)
            or acquired is not None and (type(acquired)!=int or not 0<acquired<2**40)):
        raise ValueError('invalid evidence')
    if isinstance(rows,dict):
        verified_snapshot(rows, partial='partial' in rows)
        if acquired!=rows['frames'][-1][0]:
            raise ValueError('invalid snapshot time')
        return json.dumps(rows,separators=(',',':'),sort_keys=True)
    if not isinstance(rows,list) or not 1<=len(rows)<=30:
        raise ValueError('invalid display batch')
    clean=[]
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'id','source','code','wall','state'}:
            raise ValueError('invalid fields')
        if (r['source']!='WO1C' or not re.fullmatch('[A-F0-9]{2}',r['code'])
                or r['state'] not in ('start','end','gap')
                or type(r['id']) is not int or not 1<=r['id']<=30
                or datetime.strptime(r['wall'],'%Y-%m-%dT%H:%M').isoformat(timespec='minutes')!=r['wall']):
            raise ValueError('invalid display record')
        clean.append({k:r[k] for k in ('id','source','code','wall','state')})
    if any(b['id']>=a['id'] for a,b in zip(clean,clean[1:])):
        raise ValueError('positions must decrease')
    return json.dumps(clean,separators=(',',':'))


def display_batch(db, evidence, acquired, rows):
    payload=batch_payload(evidence, acquired, rows)
    prior=db.execute('SELECT acquired,entries FROM message_display_v1 WHERE evidence=?',(evidence,)).fetchone()
    if prior:
        if prior!=(acquired,payload):
            raise ValueError('conflicting display batch')
        return False
    db.execute('INSERT INTO message_display_v1 VALUES(?,?,?)',(evidence,acquired,payload))
    return True


def display_history(db):
    """Show one verified snapshot. Never join separate or incomplete snapshots."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='message_display_v1'").fetchone():
        return None
    batch=db.execute("""SELECT acquired,entries FROM message_display_v1
        WHERE entries NOT LIKE '%"partial":true%' ORDER BY acquired DESC, rowid DESC LIMIT 1""").fetchone()
    if not batch:
        return None
    rows=json.loads(batch[1])
    native=isinstance(rows,dict)
    if native:
        rows=verified_snapshot(rows)
    ordered=[]
    for r in rows:
        if ordered and ordered[-1]['id']!=r['id']+1:
            ordered.append(dict(r,id=-r['id'],state='gap'))
        ordered.append(r)
    for r in ordered:
        r.update(acquired=batch[0],quality='A801' if native else 'display')
    return confirmed_episodes(ordered)
