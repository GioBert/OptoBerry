"""Offline WO1C diagnostic extract. No serial, network or service access."""
import argparse
import json
import math
from pathlib import Path
from protocol import parse
from validation import SLOTS


def checked(rows, sizes):
    previous = 0
    for row in rows:
        key, ts = row['address'], row['ts']
        if not math.isfinite(ts) or ts < previous:
            raise ValueError('invalid capture order')
        previous = ts
        if key in sizes:
            data = parse(bytes.fromhex(row['frame']), 1, key, sizes[key])
            if data.hex() != row['raw']:
                raise ValueError('payload mismatch ' + key)
            yield ts, key, data


def paired(primary, check):
    # Nearest within 15 seconds, no reuse. Never substitute an older good pair.
    result = dict(samples=len(primary), pairs=0, matched=0, history=[])
    j = 0
    for ts, val in primary:
        while j < len(check) and check[j][0] < ts-15:
            j += 1
        while j+1 < len(check) and abs(check[j+1][0]-ts) < abs(check[j][0]-ts):
            j += 1
        item = dict(ts=ts, value_c=None, quality='unpaired')
        if j < len(check) and abs(check[j][0]-ts) <= 15:
            t, ref = check[j]
            j += 1
            result['pairs'] += 1
            item.update(check_ts=t, quality='disagreement')
            if val == ref:
                if 0 < val < 1000:
                    item.update(value_c=val/10, quality='matched')
                    result['matched'] += 1
                else:
                    item.update(quality='outside_preview_range')
        result['history'].append(item)
    return result


def snapshot(first, second):
    flow, room, flow_ref, room_ref = [], [], [], []
    slots = {}
    def integer(data):
        return int.from_bytes(data, 'little', signed=True)
    for ts, key, data in checked(first, {'1280':8,'1800':2, **SLOTS}):
        if key == '1280':
            flow.append((ts, integer(data[4:6])))
            room.append((ts, integer(data[2:4])))
        elif key == '1800':
            flow_ref.append((ts, integer(data)))
        else:
            if key in slots and slots[key]['raw'] != data.hex():
                raise ValueError('mixed schedule versions')
            slots[key] = dict(ts=ts, raw=data.hex())
    for ts, key, data in checked(second, {'1180':10}):
        room_ref.append((ts, integer(data[4:6])))
    complete = slots.keys() == SLOTS.keys()
    return dict(flow_target=paired(flow, flow_ref), room_target=paired(room, room_ref),
                circulation=dict(count=len(slots), complete=complete,
                    days=[[slots[k] for k in list(SLOTS)[i:i+8]]
                          for i in range(0,56,8)] if complete else []))


def read_capture(path):
    with Path(path).open(encoding='ascii') as fp:
        for line in fp:
            yield json.loads(line)


def extract(first, second):
    return snapshot(read_capture(first), read_capture(second))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first')
    parser.add_argument('second')
    args = parser.parse_args()
    print(json.dumps(extract(args.first, args.second), allow_nan=False))
