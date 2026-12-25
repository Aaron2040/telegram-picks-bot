import unittest
from selector import *

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.y,cls.before,cls.variants,gains,ok,_=fc.load()
        cls.model=fit(cls.rows,cls.before,gains,ok)
    def test_integrity(self):
        verify()
        self.assertEqual(len(self.rows),1320)
        self.assertEqual(sum(map(len,self.variants)),6711)
    def test_cutoff(self):
        for i in [0,85,510,820,1240,1319]:
            r=self.rows[i]
            np.testing.assert_array_equal(allowed(self.model,r['cut'],r['lg'],r['w']),fc.permitted(i,self.rows,range(len(self.rows))))
    def test_delay(self):
        m=dict(day=np.array(['01','02','02','03','04']),lg=np.array(list('aaaba')),week=np.array([4,3,6,5,1]))
        self.assertEqual(list(allowed(m,'03','a',4)),[1])
    def test_future_mutation(self):
        i=1260;g=self.rows[i];ix=allowed(self.model,g['cut'],g['lg'],g['w'])
        copy={k:v.copy() for k,v in self.model.items()}
        recent=np.setdiff1d(np.arange(1320),ix)
        copy['reward'][recent]=9999;copy['ok'][recent]=False;copy['x'][recent]=5e12
        def result(m):return route(m,ix,self.before[i],self.variants[i],g['features'])
        self.assertEqual(result(copy),result(self.model))
    def test_match_dependent(self):
        x=np.zeros((200,1,8));x[100:]=1
        m=dict(x=x,ok=np.ones((200,1,TOTAL),bool),reward=np.ones((200,1,TOTAL)))
        m['reward'][100:]=-1
        self.assertTrue(np.all(local(m,np.arange(200),0,np.zeros(8))[0]>0))
        self.assertTrue(np.all(local(m,np.arange(200),0,np.ones(8))[0]<0))
        self.assertFalse(local(m,np.arange(99),0,np.ones(8))[0].any())
    def test_v2_return(self):
        g=self.rows[-1]
        for idx in [np.array([],int),np.arange(10)]:
            p=route(self.model,idx,self.before[-1],self.variants[-1],g['features'])
            self.assertEqual(p['fuentes'],[BASE]*TOTAL)
            self.assertEqual(p['estimacion'],self.before[-1]['estimacion'])
    def test_no_advantage(self):
        g=self.rows[-1];ix=allowed(self.model,g['cut'],g['lg'],g['w'])
        m={**self.model,'reward':np.zeros_like(self.model['reward'])}
        self.assertEqual(route(m,ix,self.before[-1],self.variants[-1],g['features'])['fuentes'],[BASE]*TOTAL)
    def test_channels(self):
        self.assertEqual(fc.order([2,0],[[1,1],[2,0],[2,1]]),[[2,0],[1,1],[2,1]])
        self.assertEqual(fc.order([2,0],[[1,1],[1,0],[2,1]]),[[2,0],[1,1],[1,0]])
    def test_const(self):
        m=dict(x=np.ones((105,1,8)),ok=np.ones((105,1,TOTAL),bool),reward=np.ones((105,1,TOTAL)))
        np.testing.assert_allclose(local(m,np.arange(105),0,np.ones(8))[0],105/130)
if __name__=='__main__':unittest.main()
