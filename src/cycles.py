"""Observed compressor transitions. Missing intervals never count as off time."""
def summarize(rows, start, end):
    prev=opened=None
    starts=seconds=covered=0
    lengths=[]
    high=-1
    for seq,t,v,q in rows:
        if seq<=high or q!='ok' or v not in (0,1):
            prev=opened=None
            high=max(high,seq)
            continue
        high=seq
        if prev is None or not 0<t-prev[0]<=20:
            opened=None
        else:
            span=t-prev[0]
            covered+=span
            seconds+=span*int(prev[1])
            if not prev[1] and v:
                starts+=1
                opened=t
            if prev[1] and not v and opened is not None:
                lengths.append(t-opened)
                opened=None
        prev=(t,v)
    return dict(starts=starts,complete=len(lengths),seconds=seconds,
                mean=round(sum(lengths)/len(lengths)) if lengths else None,
                coverage=round(100*covered/(end-start),1),end=end)


def report(db,now):
    start=now-86400
    def rows():
        for lo in range(start,now,1800):
            yield from db.execute("""SELECT seq,utc,value,quality FROM samples INDEXED BY sample_time
                WHERE utc>=? AND utc<? AND address='0480' ORDER BY utc""",(lo,lo+1800)).fetchall()
    return summarize(rows(),start,now)
