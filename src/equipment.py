"""Read the optional, operator-owned equipment inventory. Never serve the file."""
import json
from pathlib import Path
import re

from protocol import PLAN


def text(value):
    return (isinstance(value, str) and 0 < len(value) <= 180 and value.isprintable()
            and all(part.strip() for part in value.split('|')) and value.count('|') <= 1)


def panel_profile(path):
    if not path.exists():
        return dict(live=False, equipment=False)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 512:
        raise ValueError('Invalid panel profile')
    data = json.loads(path.read_bytes())
    if (not isinstance(data, dict) or set(data) != {'live', 'equipment'}
            or not all(type(v) is bool for v in data.values())):
        raise ValueError('Invalid panel options')
    return data


def inventory(path):
    if path is None:
        return []
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected a regular inventory file')
    with path.open('rb') as stream:
        raw = stream.read(32769)
    if len(raw) > 32768:
        raise ValueError('Inventory too large')
    data = json.loads(raw.decode('utf-8'))
    if (not isinstance(data, dict) or set(data) != {'schema', 'items'}
            or type(data['schema']) is not int or data['schema'] != 1
            or not isinstance(data['items'], list) or len(data['items']) > 32):
        raise ValueError('Invalid inventory schema')
    used = set()
    for item in data['items']:
        if (not isinstance(item, dict) or set(item) != {'keys', 'label', 'model', 'notes'}
                or not text(item['label']) or not text(item['model'])
                or not isinstance(item['notes'], list) or len(item['notes']) > 8
                or not all(text(note) for note in item['notes'])
                or not isinstance(item['keys'], list) or not 1 <= len(item['keys']) <= 16):
            raise ValueError('Invalid equipment fields')
        for key in item['keys']:
            if (not isinstance(key, str) or key in used
                    or (key not in PLAN and not re.fullmatch('[a-z][a-z0-9_-]{0,30}', key))):
                raise ValueError('Invalid or duplicate equipment key')
            used.add(key)
    return data['items']
