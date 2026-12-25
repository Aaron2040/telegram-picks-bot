import unittest
import numpy as np
from comparar import market,preview,evaluate,interval,c,WEIGHT
class Tests(unittest.TestCase):
    def setUp(self):
        self.f=dict(calibrar=True,simulacion=True,top3=False,goles=False)
        a=np.array([1.45,1.2])
        self.row=dict(probabilidad=[.44,.30,.26],estimacion=[[1.45],[1.2]],
                      marcadores=[dict(local=i,visita=j) for i,j in c.leading(c.poisson(a),3)])
        self.odds={'B365H':'2','B365D':'3','B365A':'5','BWH':'2','BWD':'3','BWA':'5'}
    def test_cierre_fuera(self):
        d=self.odds.copy()
        before=market(d)[0]
        for key in ['B365C','BWC','Avg','Max','BFE']:
            d.update({key+s:1.1+i for i,s in enumerate('ADH')})
        np.testing.assert_array_equal(before,market(d)[0])
        np.testing.assert_allclose(before,np.array([.5,1/3,.2])/(.5+1/3+.2))
    def test_minimo(self):
        for odd in ['','abc','nan','1','-1','inf',None]:
            self.assertEqual(market(dict(self.odds,BWH=odd)),(None,1))
    def test_suma(self):
        q=market(self.odds)[0]
        res=preview(self.row,q,self.f)
        p,mat=res['Mezcla']
        np.testing.assert_allclose(p,(1-WEIGHT)*np.array(c.calibrated(self.row['probabilidad']))+WEIGHT*q)
        np.testing.assert_allclose(np.bincount(c.MASK.ravel(),weights=mat.ravel()),p)
        self.assertAlmostEqual(mat.sum(),1)
        self.assertAlmostEqual(mat[2,0]/mat[1,0],res['V2'][1][2,0]/res['V2'][1][1,0])
    def test_mercado_sin_marcador(self):
        q=market(self.odds)[0]
        self.assertEqual(len(evaluate(preview(self.row,q,self.f)['Mercado'],(2,1))),3)
        self.assertEqual(list(preview(self.row,None,self.f)),['V2'])
    def test_no_filtrar(self):
        q=market(self.odds)[0]
        a=preview(self.row,q,self.f)
        self.row.update(real=[[9],[0]])
        b=preview(self.row,q,self.f)
        np.testing.assert_array_equal(a['Mezcla'][1],b['Mezcla'][1])
        np.testing.assert_array_equal(a['Mezcla'][0],b['Mezcla'][0])
    def test_por_fecha(self):
        x=np.array([[1.],[-1.],[0.]])
        self.assertEqual(interval(x,['a','a','b'],100),[[0.,0.,0.]])
    def test_proyeccion_con_igualdad(self):
        p=np.asarray(c.calibrated(self.row['probabilidad']))
        trial=preview(self.row,p,self.f)
        np.testing.assert_allclose(trial['Mezcla'][1],trial['Control'][1])
if __name__=='__main__':unittest.main()
