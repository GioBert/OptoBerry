import unittest
from protocol import packet
from wo1c_snapshot import snapshot, SLOTS


def row(t, addr, data):
    raw = bytes.fromhex(data)
    frame = bytes([6])+packet(bytes([1,1])+bytes.fromhex(addr)+bytes([len(raw)])+raw)
    return dict(ts=t,address=addr,raw=data,frame=frame.hex())


class SnapshotTests(unittest.TestCase):
    def test_offsets(self):
        r=snapshot([row(10,'1800','2601'),row(25,'1280','1213b40026010011')],
                   [row(30,'1180','02010300b40000008001')])
        self.assertEqual(r['flow_target']['history'][0]['value_c'],29.4)
        self.assertEqual(r['room_target']['history'][0]['value_c'],18)
        self.assertFalse(r['circulation']['complete'])

    def test_missing_and_mismatch(self):
        r=snapshot([row(1,'1800','2601'),row(2,'1280','1213b40025010011'),
                    row(3,'1280','1213b40026010011')],[row(19,'1180','02010300b40000008001')])
        self.assertEqual(r['flow_target']['pairs'],1)
        self.assertEqual(r['room_target']['pairs'],0)
        self.assertEqual(r['flow_target']['matched'],0)

    def test_schedule(self):
        rows=[row(i,k,'000002') for i,k in enumerate(SLOTS)]
        self.assertEqual(len(snapshot(rows,[])['circulation']['days']),7)
        self.assertEqual(snapshot(rows[:-1],[])['circulation']['days'],[])
        with self.assertRaises(ValueError):
            snapshot(rows+[row(60,'9318','000000')],[])

    def test_bad_frame(self):
        r=row(1,'1800','2601')
        r['frame']=r['frame'][:-2]+'ff'
        with self.assertRaises(ValueError):
            snapshot([r],[])
