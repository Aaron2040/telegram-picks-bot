"""Comprobaciones reproducibles de la estimación de marcadores por fecha."""
import unittest
import numpy as np
from modelo_europa import marcador as scores
from modelo_europa.entrenar import simulate

class TestMarcador(unittest.TestCase):
    def test_probabilidades_y_simulaciones(self):
        rates=np.array([[1.4,1.1],[.9,2.0]])
        grid,prob=scores.distribution(rates)
        self.assertTrue(np.all((prob>=0)&(prob<=1)))
        self.assertTrue(np.all(prob.sum(1)<=1.000001))
        for i,mu in enumerate(rates):
            values=simulate(mu[:,None],377,100000,goals_only=True)[:,:,0]
            counts=np.zeros((7,7))
            keep=values[(values<7).all(1)]
            np.add.at(counts,(keep[:,0],keep[:,1]),1)
            np.testing.assert_allclose(prob[i],counts[grid[:,0],grid[:,1]]/len(values),atol=.004)

    def test_no_aprende_de_fechas_reservadas(self):
        rng=np.random.default_rng(42)
        days=np.repeat([f'2026-10-{d:02}' for d in range(1,31)],12)
        x=rng.random((len(days),2,267))
        x[:,:,:11]=0
        x[:,0,0]=1
        x[:,:,1]=1
        y=rng.poisson(1.45,(len(days),2,1)).astype(float)
        def loss(mu,real):
            return (mu-real*np.log(mu)).sum(1)
        cutoff='2026-10-23'
        first=scores.select(days,x,y,cutoff,loss)
        self.assertEqual(first['configuraciones'],108)
        self.assertEqual(first['bloques'],6)
        x[days>=cutoff]=np.nan
        y[days>=cutoff]=np.nan
        self.assertEqual(first,scores.select(days,x,y,cutoff,loss))

    def test_sin_historial_suficiente(self):
        self.assertIsNone(scores.select(np.array(['2026-09-20']),None,None,'2026-09-20',None))
