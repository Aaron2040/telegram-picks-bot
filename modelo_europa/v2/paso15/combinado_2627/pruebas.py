import unittest
from combinado import *
class TestFC2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=load()
    def test_first_inside(self):
        self.assertEqual(order([0,1],[[1,1],[0,1],[2,1]]),[[0,1],[1,1],[2,1]])
    def test_first_outside(self):
        self.assertEqual(order((0,1),[[1,1],[1,0],[2,1]]),[[0,1],[1,1],[1,0]])
    def test_threshold_and_ties(self):
        gains=np.zeros((120,len(FACTORS),TOTAL),int)
        mask=np.ones_like(gains);gains[1,0,1]=gains[1,1,1]=1
        self.assertEqual(select(gains,mask,np.arange(99)),[BASE]*TOTAL)
        self.assertEqual(select(gains,mask,np.arange(104))[1],'I')
        mask[8,1,1]=0
        self.assertEqual(select(gains,mask,np.arange(104))[1],'O')
    def test_filter(self):
        rows=[dict(lg=lg,cut=day,day=day,w=w) for lg,day,w in [('A','2026-12-02',1),('A','2026-12-03',2),('A','2026-12-01',2),('B','2026-12-03',3),('B','2026-12-04',2),('B','2026-12-02',4)]]
        self.assertEqual(list(permitted(1,rows,np.arange(6))),[0,5])
    def test_mutation(self):
        rows,_,orig,cand,gains,mask,_=self.inputs
        j=1050
        ix=permitted(j,rows,np.arange(len(rows)))
        copy=gains.copy();copy[np.setdiff1d(np.arange(len(rows)),ix)]=400
        a=merge(orig[j],cand[j],select(gains,mask,ix))
        b=merge(orig[j],cand[j],select(copy,mask,ix))
        self.assertEqual(a,b)
    def test_safeguards(self):
        _,_,orig,_,_,_,_=self.inputs
        b=orig[0];fake={**b,'estimacion':[[0]*12]*2,'valid':[True]*TOTAL}
        plan=[BASE]*TOTAL
        plan[8]=plan[9]='P'
        c=merge(b,{'P':fake},plan)
        self.assertEqual(c['estimacion'],b['estimacion'])
        self.assertEqual(merge(b,{},FIXED)['fuentes'],[BASE]*TOTAL)
    def test_diagnostic(self):
        rows,_,_,_,gains,mask,par=self.inputs
        fit=frozen_model(rows,gains,mask,par)
        self.assertEqual(fit['seleccion'],FIXED)
        self.assertEqual(fit['hasta'],'2026-12-22')
    def test_offline(self):
        rows,_,orig,_,gains,mask,par=self.inputs
        fit=frozen_model(rows,gains,mask,par)
        with self.assertRaises(ValueError):predict_future(fit,'2026-12-22',orig[0],{})
        b=predict_future(fit,'2026-12-23',orig[0],{})
        self.assertEqual(b['marcadores'],orig[0]['marcadores'])
        p=predict_future(fit,'2026-12-23',orig[-1],rows[-1]['features'])
        self.assertEqual(len(p['marcadores']),3)
        self.assertAlmostEqual(sum(p['probabilidad']),1)
    def test_integrity(self):integrity()
if __name__=='__main__':unittest.main()
