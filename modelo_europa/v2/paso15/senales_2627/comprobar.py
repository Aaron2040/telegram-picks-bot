import unittest
from copy import deepcopy
from modelo import *
from preparar_senales import binary,prices,features
from btts import fair as fair_btts

class Control(unittest.TestCase):
    def setUp(self):
        self.mat=c.poisson((1.8,.85))
        self.base={'mu':[1.8,.85],'p':[.43,.32,.25],'top':[list(t) for t in c.leading(self.mat,3)]}
    def test_cierre_ignorado(self):
        self.assertEqual(prices({'B365C>2.5':1.8,'B365C<2.5':2.1,'B365CAHH':1.4,'B365CAHA':3,'AHCh':0}),{})
        self.assertAlmostEqual(binary('2','4'),2/3)
        self.assertIsNone(binary('nan',1))
    def test_btts(self):
        items=[dict(match_id='m',event_id='e',bookmaker=book,selection=s,odds=o) for book in ('a','b') for s,o in [('yes',2),('no',3)]]
        self.assertAlmostEqual(fair_btts(items,('m','e'))[0],.6)
        self.assertIsNone(fair_btts(items[:-1],('m','e')))
    def test_event(self):
        self.assertFalse(settlement('MAM',None)[0][0,2])
        self.assertTrue(settlement('MAM',None)[0][1,1])
        self.assertFalse(settlement('M2.5',2.5)[0][1,1])
        self.assertTrue(settlement('M2.5',2.5)[0][1,2])
    def test_devoluciones(self):
        for h,i,j,w,l in [(0,1,1,0,0),(-.25,1,1,0,.5),(.25,0,0,.5,0),(-.75,2,1,.5,0),(.75,1,2,0,.5),(-1.5,3,1,1,0)]:
            a,b=settlement('MAH',h)
            self.assertEqual((a[i,j],b[i,j]),(w,l))
    def test_sin_cambio(self):
        for name,line in [('MAM',None),('M2.5',2.5),('MAH',-.75)]:
            for m in init(self.base):
                win,loss=settlement(name,line)
                p=fair(m,win,loss)
                np.testing.assert_allclose(project(m,name,line,p),m)
                q=project(m,name,line,.7)
                self.assertAlmostEqual(fair(q,win,loss),.8*p+.2*.7)
                self.assertAlmostEqual(q.sum(),1)
    def test_sin_conocer_resultado(self):
        x=dict(id='1',base=self.base,offers={'M2.5':[.6,2.5]},y=[1,0])
        params={n:{} for n in FACTORS}
        p=predict(x,params)
        x['y']=[0,8]
        np.testing.assert_array_equal(p['M2.5'][0],predict(x,params)['M2.5'][0])
    def test_anteriores(self):
        h=defaultdict(list)
        for t in ('A','B'):
            h['E',t]=[('2026-09-05',1,Counter(z=1),1),('2026-09-06',2,Counter(x=1),1),('2026-09-07',4,Counter(y=9),3),('2026-09-08',2,Counter(x=7),1)]
        vals,last=features(h,'E',('A','B'),'2026-09-08',4)
        self.assertEqual(last,'2026-09-06')
        self.assertEqual(vals['F1'],[0,0])
    def test_entrenamiento(self):
        data=[dict(id=i,day='2026-09-01' if i<100 else '2026-09-02',latest='2026-08-01',lg='A',w=1 if i<100 else 2,
              features={'F1':[.2,.1]},base=self.base,y=[1,0]) for i in range(102)]
        a=factor_fit(data,'F1')
        self.assertEqual(set(a),{100,101})
        data[100]['y']=[1,5]
        self.assertEqual(factor_fit(data,'F1'),a)
    def test_cero(self):
        mu=adjusted(self.base,[1,2],[0,1,1])
        np.testing.assert_allclose(mu,self.base['mu'])
if __name__=='__main__':unittest.main()
