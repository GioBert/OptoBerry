import unittest
from publisher import render

class Tests(unittest.TestCase):
    def test_snapshot(self):
        rows = {k:dict(value=0,utc=100,unit='',raw='00') for k in ('0700','0704','0708','0710','0480')}
        from protocol import PLAN
        names = {k:[str(i),'','',''] for i,k in enumerate([k for k in PLAN if k not in ('0494','0710')][:19])}
        for k in names:
            rows[k]=dict(value=0,utc=100,unit='',raw='00')
        names.update({'time':['last','','',''],'check':['bits','','',''],'0710':['history','','',''],'0494':['valve','','','','A|B']})
        rows['0494']=dict(value=1,utc=100,unit='',raw='01')
        out=render(rows,names,105)
        self.assertEqual(len(out),23)
        self.assertEqual(out['bits'],'Blocchi a zero')
        self.assertEqual(out['valve'],'B')
        self.assertEqual(out['history'],'0x00')
        rows['0700']['raw']='10'
        self.assertEqual(render(rows,names,105)['bits'],'Bit presenti')
        with self.assertRaises(ValueError):
            render(rows,names,999)
        rows['0480']['unit']='bar'
        with self.assertRaises(ValueError):
            render(rows,names,105)
