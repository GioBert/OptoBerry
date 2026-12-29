"""Socket-activated, bounded SQLite reader. Only numeric telemetry and derived events leave this process."""
import json
import sqlite3
import sys
import time
from protocol import PLAN
from wo1c_plus import HISTORY


def options(key, hours):
    if key in ('cycles','alerts') and str(hours)=='24':
        return key,24
    if isinstance(key,str) and key in HISTORY and str(hours) in ('1','6','24','168'):
        return key,int(hours)
    if (not isinstance(key, str) or key not in PLAN or PLAN[key][2] == 'raw'
            or str(hours) not in ('1', '6', '24', '168')):
        raise ValueError('unsupported selection')
    return key, int(hours)


def query(db, key, hours, now):
    key, hours = options(key, hours)
    if key=='alerts':
        from alerts import timeline
        return timeline(db,now)
    if key=='cycles':
        from cycles import report
        return report(db,now)
    start = now - hours * 3600
    size = max(60 if key in HISTORY else PLAN[key][0], (now - start + 479) // 480)
    result = []
    # Release the WAL read lock between chunks, including on slow storage.
    for offset in range(0, hours * 3600, size * 24):
        lo = start + offset
        hi = min(now, lo + size * 24)
        result.extend(db.execute("""
            SELECT ? + ((utc-?)/?) * ?, min(value), max(value), avg(value), count(*), min(seq), max(seq)
            FROM samples WHERE utc>=? AND utc<? AND address=? AND value IS NOT NULL
              AND quality NOT IN ('missing_factor','check_state')
            GROUP BY ((utc-?)/?) ORDER BY 1
        """, (start, start, size, size, lo, hi, key, start, size)).fetchall())
    # Suppress bins that interleave by acquisition sequence after a clock rollback.
    suspect = set()
    # A clock rollback can cross several bins. Compare against both
    # sequence envelopes, not just immediate neighbours.
    highest = 0
    for i, row in enumerate(result):
        if row[5] <= highest:
            suspect.add(i)
        highest = max(highest, row[6])
    lowest = float('inf')
    for i in reversed(range(len(result))):
        if result[i][6] >= lowest:
            suspect.add(i)
        lowest = min(lowest, result[i][5])
    return dict(start=start, end=now, step=size, uncertain=bool(suspect),
                points=[r[:5] for i, r in enumerate(result) if i not in suspect])


if __name__ == "__main__":
    key, hours = json.loads(sys.stdin.buffer.readline(100))
    con = sqlite3.connect("file:/var/lib/optoberry/data.sqlite?mode=ro", uri=True, timeout=.4)
    if key == 'energy':
        from energy import report
        data = report(con, hours, int(time.time()))
    else:
        data = query(con, key, hours, int(time.time()))
    print(json.dumps(data, separators=(',', ':')))
