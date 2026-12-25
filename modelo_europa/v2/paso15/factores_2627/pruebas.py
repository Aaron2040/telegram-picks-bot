import unittest
from modelo_fc import *
from datos_fc import controls,validate_xi
class Check(unittest.TestCase):
    def setUp(self):
        self.X=np.arange(240).reshape(120,2)/240
        self.mu=np.ones((120,2,12))*2
        self.mu[:,:,10]=50
        self.y=self.mu.copy()
        self.y[:,:,0]+=self.X
    def test_identity(self):
        params=fit(self.X,self.mu,self.mu)
        np.testing.assert_allclose(apply(self.X[0],self.mu[0],params),self.mu[0])
    def test_cards(self):
        params=fit(self.X,self.mu,self.y)
        self.assertGreater(params['weights'][0],0.)
        self.assertEqual(list(params['weights'][5:7]),[0,0])
        self.assertEqual(sum(apply(self.X[0],self.mu[0],params)[:,10]),100)
    def test_small(self):
        self.assertIsNone(fit(self.X[:99],self.mu[:99],self.y[:99]))
        self.assertIsNone(fit(self.X*0,self.mu,self.y))
    def test_partial(self):
        self.y[:60,:,11]=np.nan
        model=fit(self.X,self.mu,self.y)
        self.assertEqual(model['weights'][11],0)
        self.assertEqual(model['samples'][11],0)
    def test_anti_leak(self):
        rows=[dict(lg='Uno',cut=str(i).zfill(3),day=str(i).zfill(3),w=i,features={'T':self.X[i]}) for i in range(120)]
        rows[117]['day']='119';rows[118]['w']=119
        before=rolling(rows,'T',self.mu,self.y)[0][-1]
        self.y[117:,:,:]=5
        np.testing.assert_array_equal(before,rolling(rows,'T',self.mu,self.y)[0][-1])
        self.assertNotIn(118,permitted(119,rows,range(120)))
        self.assertNotIn(117,permitted(119,rows,range(120)))
    def test_inputs(self):
        future=[(('A','2026-10-10',2,'X','Y'),[{},{}]),(('A','2026-10-04',3,'X','Y'),[{},{}])]
        self.assertEqual(controls(future,'A','2026-10-10',3,['X','Y'],[]),{})
        self.assertIsNone(validate_xi([]))
    def test_probabilities(self):
        b={'mu':[1.73,1.1],'p':[.56,.27,.17]}
        s,p=scoreline(b,b['mu'])
        np.testing.assert_allclose(p,b['p'])
        s,p=scoreline(b,[1.91,.97])
        self.assertAlmostEqual(p.sum(),1)
        self.assertAlmostEqual(s.sum(),1)
    def test_full(self):
        rows=read(P/'entradas.json')
        self.assertEqual(len(rows),1320)
        self.assertEqual(len(set(r['id'] for r in rows)),1320)
        self.assertTrue(all(r['day']>=r['cut'] and r['w']>=2 for r in rows))
        self.assertEqual(set().union(*(set(r['features']) for r in rows)),set(FACTORS))
    def test_boot(self):
        w=boot(['a','a','b'])
        self.assertTrue((intervals(w,np.zeros((3,2)))==0).all())
        self.assertTrue(set(np.round(intervals(w,np.array([2,0,0]))[:,0],4))<={0,1,.6667})
    def test_render(self):
        w=boot(['a']*120)
        vals=stats(self.mu,self.mu,self.y,np.ones((120,12),bool),w)
        self.assertEqual(vals['Goles']['aciertos_fc'],120)
        self.assertEqual(vals['Remates']['aciertos_fc'],240)
        self.assertEqual(vals['Remates']['delta'],0.)
    def test_frozen(self):
        verify()
if __name__=='__main__':unittest.main()
