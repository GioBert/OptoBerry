import sqlite3
import unittest
from alerts import BLOCKS, current, discovery
from history import query


def block(*numbers):
    return sum(1 << n for n in numbers).to_bytes(32,'little').hex()


class AlertTests(unittest.TestCase):
    def setUp(self):
        self.rows = {k:dict(utc=500, raw=block()) for k in BLOCKS}
        self.rows['0710'] = dict(utc=500, raw='aa'+'00'*8)

    def test_stored_not_live(self):
        self.assertFalse(current(self.rows, 500)['active'])
        self.rows['0700']['raw'] = block(170)
        self.rows['0480'] = dict(utc=500,quality='ok',value=0)
        state = current(self.rows, 500)
        self.assertEqual((state['stopped'],state['level'],state['codes']), (True,'warning','0700-AA'))
        self.assertFalse(current(self.rows, 535)['stopped'])
        self.rows['0700']['raw'] = block()
        self.assertFalse(current(self.rows, 535)['active'])

    def test_unknown_and_concurrent(self):
        self.rows['0704']['raw'] = block(170,255)
        self.assertEqual(current(self.rows,500)['level'],'attention')
        self.rows['0700']['raw'] = block(170,0)
        self.assertEqual(current(self.rows,500)['count'],4)
        self.assertEqual(current(self.rows,500)['level'],'warning')

    def test_unavailable(self):
        for now in (499,571):
            self.assertIsNone(current(self.rows,now)['active'])
        for bad in ('', 'xx', '00', None):
            self.rows['0708']['raw'] = bad
            self.assertIsNone(current(self.rows,500)['active'])
        self.assertIsNone(current({},500)['active'])

    def test_history(self):
        db = sqlite3.connect(':memory:')
        db.execute('create table samples(seq integer primary key,utc,address,raw,quality,value)')
        for stamp,mask in [(100,()),(130,(170,)),(160,(170,)),(190,()),(220,(170,)),(330,())]:
            db.execute("insert into samples(utc,address,raw,quality) values(?,'0700',?,'raw')",
                       (stamp,bytes.fromhex(block(*mask))))
        db.executemany("insert into samples(utc,address,value,quality) values(?,?,?,'ok')",
                       [(132,'0480',0),(190,'16A4',700),(191,'0480',1),
                        (200,'16A4',800),(201,'0480',1)])
        data = query(db,'alerts',24,350)
        self.assertTrue(data['gaps'])
        gap, closed = data['events']
        self.assertEqual(closed['restart'],191)
        self.assertEqual((gap['state'],gap['end']),('gap',None))
        self.assertEqual((closed['state'],closed['end']-closed['start']),('ended',60))
        self.assertRaises(ValueError,query,db,'alerts',168,350)
        db.close()

    def test_discovery(self):
        self.assertEqual(len(discovery()),4)
        for config in discovery().values():
            self.assertEqual(config['expire_after'],45)
            self.assertNotIn('command_topic',config)
