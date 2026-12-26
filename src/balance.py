"""One interval, one destination. Inputs are ordered WO1C samples in UTC."""
from math import isfinite

MODES = ('dhw', 'heat', 'defrost', 'other', 'off')
EXTRA = ('0106','04C6','16A0')


def power(v):
    return v if v is not None and isfinite(v) and 0 <= v < 65535 else None


def point(t, recent):
    def get(k, limit=15):
        stamp, v = recent.get(k, (0, None))
        return v if 0 <= t-stamp <= limit else None

    comp, valve, flag = get('0480',8), get('0494'), get('04C6')
    forward, back = get('0105'), get('0106')
    watts, output = power(get('16A4',8)), power(get('16A0',8))
    mode = 'other'
    if comp == 0:
        mode = 'off'
    elif comp == 1 and flag == 1:
        mode = 'defrost'
    elif (comp == 1 and flag == 0 and valve in (0,1)
          and forward is not None and back is not None and -40 < back < forward < 100
          and output is not None and 0 < output <= 15000 and watts):
        mode = 'dhw' if valve else 'heat'
    return t, mode, watts, output


class Balance:
    def __init__(self):
        self.prev = None
        self.mode = 'unknown'
        self.bins = {k:[0,0.,0.] for k in MODES}

    def push(self, t, recent):
        if recent is None:
            self.prev = None
            self.mode = 'unknown'
            return
        prev, self.prev = self.prev, point(t, recent)
        self.mode = 'unknown'
        if not prev or not 0 < t-prev[0] <= 15:
            return
        _, mode, w, q = self.prev
        if w is None or prev[2] is None:
            return
        if mode != prev[1]:
            mode = 'other'
        dt = t-prev[0]
        self.mode = mode
        bucket = self.bins[mode]
        bucket[0] += dt
        bucket[1] += (w+prev[2])*dt/7200000
        if mode in ('dhw','heat'):
            bucket[2] += (q+prev[3])*dt/7200000

    def summary(self, span):
        measured = sum(b[0] for b in self.bins.values())
        result = dict(method=1, mode=self.mode, measured_s=measured,
                      coverage=round(100*measured/span,2) if span else 0)
        for k, (seconds, el, th) in self.bins.items():
            result[k+'_s'] = seconds
            result[k+'_kwh'] = round(el,6) if measured else None
            if k in ('dhw','heat'):
                result[k+'_thermal_kwh'] = round(th,6) if measured else None
                result[k+'_ratio'] = round(th/el,3) if seconds>=300 and el>=0.05 else None
        result['electric_kwh'] = round(sum(b[1] for b in self.bins.values()),6) if measured else None
        return result
