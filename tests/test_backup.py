"""Synthetic recovery fixtures, no controller, network or service."""
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

import backup


class Format(unittest.TestCase):
    def test_migration(self):
        uid = str(uuid4())
        old = dict(format='optoberry', version=1, kind='system', id=uid,
                   created=100, home='Home', plant='Plant', files={})
        self.assertEqual(backup.header(old)['names'], ['Home', 'Plant'])
        for bad in [dict(version=3), dict(version=True), dict(id='bad'),
                    dict(kind='commands'), dict(extra=1)]:
            with self.assertRaises(ValueError):
                backup.header(dict(old, **bad))

    def test_staged_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / 'stage'
            source.mkdir()
            (source/'a').write_text('new')
            (source/'b').write_text('new')
            (root/'b').write_text('existing')
            with self.assertRaises(FileExistsError):
                backup.publish(source, root)
            self.assertFalse((root/'a').exists())
            self.assertEqual((root/'b').read_text(), 'existing')

    def test_collector_precision(self):
        row = [1, 100, '1970-01-01T01:01:40.985763+01:00', '0105', '0000', 0, '°C', 'ok', '00']
        self.assertEqual(backup.sample(row)[2], row[2])
        row[1] += 1
        with self.assertRaises(ValueError):
            backup.sample(row)

    def test_retention(self):
        from optoberry import database, prune
        db = database(':memory:')
        self.addCleanup(db.close)
        db.execute('INSERT INTO samples(utc) VALUES (10)')
        db.execute('INSERT INTO restored VALUES (1)')
        db.execute('INSERT INTO samples(utc) VALUES (10)')
        prune(db, 20 * 86400)
        self.assertEqual(db.execute('SELECT seq FROM samples').fetchall(), [(1,)])

    def test_host(self):
        self.assertEqual(backup.host('broker.example.invalid'), 'broker.example.invalid')
        for bad in ['user@host', 'host:123', 'host\nOTHER=1', '$value', 'a/b']:
            with self.assertRaises(ValueError):
                backup.host(bad)

    def test_history(self):
        row = [1, 100, '1970-01-01T00:01:40+00:00', '0105', '0000', 0, '°C', 'ok', '00']
        self.assertEqual(backup.sample(row)[4], bytes(2))
        for index, value in [(0, -1), (3, 'commands'), (4, 'xx'), (5, float('inf'))]:
            bad = row.copy()
            bad[index] = value
            with self.assertRaises(ValueError):
                backup.sample(bad)
