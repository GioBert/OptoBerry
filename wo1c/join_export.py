"""Join a trusted local WO1C XMLV export to the reference, without exporting values."""
import argparse
import csv
from pathlib import Path
import xml.etree.ElementTree as ET


def clean(text):
    text = ' '.join((text or '').split())
    return "'" + text if text.startswith(('=', '+', '-', '@')) else text


def extract(path):
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Unexpected export size")
    root = ET.parse(path).getroot()
    points = {p.findtext('{*}Id') for p in root.findall('{*}ecnDataPoint')
              if p.findtext('{*}DataPointTypeId') == '356'}
    if not points:
        raise ValueError("Expected WO1C data point type 356")
    records = set()
    for entry in root.findall('{*}ecnEventLog'):
        if entry.findtext('{*}DataPointId') not in points:
            continue
        def field(key):
            return clean(entry.findtext('{*}' + key))
        key = field('EventTypeId')
        if not key.isdecimal():
            raise ValueError("Invalid event ID")
        label = field('EventTypeName').removeprefix("'@@viessmann.eventtype.name.")
        records.add((key, clean(label), field('DataType'), field('Unit')))
    if not records:
        raise ValueError("No WO1C records")
    return sorted(records, key=lambda r: (int(r[0]), r[1:]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xmlv', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    records = extract(args.xmlv)
    with Path(__file__).with_name('events.csv').open(encoding='utf-8-sig', newline='') as stream:
        index = {x['event_id']: x for x in csv.DictReader(stream, delimiter=';')}
    with args.output.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter=';')
        writer.writerow(['event_id', 'local_name', 'type', 'unit', 'candidate_addresses', 'basis'])
        for key, label, dtype, unit in records:
            row = index.get(key, {})
            writer.writerow([key, label, dtype, unit, row.get('matching_bases') or row.get('candidate_addresses', ''),
                             row.get('basis', 'not-indexed')])
    print(len(records), 'distinct metadata records')


if __name__ == '__main__':
    main()
