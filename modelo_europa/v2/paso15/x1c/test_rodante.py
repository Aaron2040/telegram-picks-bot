import unittest
import numpy as np
from . import rodante as m
from .informe import distribution,rank

class X1cTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.games=m.prepare()

    def test_sin_carga(self):
        self.assertEqual({g['y'] for g in self.games},{2023,2024})
        self.assertTrue(all('carga' not in g['features'] for g in self.games))
        self.assertEqual(len(m.GRID),18)

    def test_ajuste_sin_futuro(self):
        for name in m.NAMES:
            pool,test,mask,s=m.inputs(self.games,'goles',name)
            mat=m.matrix(pool,test,mask,s,'goles')
            n=len(pool)*2
            a=m.roll(mat,n,365,3,end=1)
            mat[3][n:]=42.
            b=m.roll(mat,n,365,3,end=1)
            np.testing.assert_equal(a,b)
            self.assertAlmostEqual(sum(distribution(a[0])[:3]),1)
            with self.assertRaises(AssertionError):m.fit(mat,n+1,mat[4][n],365,3,None)

    def test_reproduce_estimador_sin_decaimiento(self):
        for name in m.NAMES:
            pool,test,mask,s=m.inputs(self.games,'goles',name)
            mat=m.matrix(pool,test,mask,s,'goles')
            pred=m.roll(mat,2*len(pool),np.inf,s['lambda_l2'],end=2)
            expected=m.glm.predict(s,[g for g,ok in zip(test,mask) if ok][:len(pred)])
            # Verificar la primera fecha antes de añadir nuevas observaciones.
            d=mat[4][len(pool)*2:]
            n=int((d==d[0]).sum())//2
            np.testing.assert_allclose(pred[:n],expected[:n],rtol=1e-6)

    def test_desempate(self):
        self.assertLess(rank(dict(logloss=1,l2=12,vida=180,mae=1)),
                        rank(dict(logloss=1,l2=3,vida=180,mae=1)))
