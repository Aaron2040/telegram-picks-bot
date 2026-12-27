import unittest
import numpy as np
from . import modelo as m, comparar as e
from ..r2.datos import Fixture, Ref


class TestX7(unittest.TestCase):
    def test_marginales(self):
        for mu in ((.12,5.2),(1.6,1.4),(2.,2.),(4.,.23)):
            control=m.capas.poisson(mu)
            np.testing.assert_array_equal(m.joint(mu,0),control)
            for theta in (-5.,-.2,.001,.5,5.):
                grid=m.joint(mu,theta)
                self.assertTrue((grid>=0).all())
                self.assertAlmostEqual(grid.sum(),1)
                for axis in (0,1):
                    np.testing.assert_allclose(grid.sum(axis),control.sum(axis),atol=1e-12)
                np.testing.assert_allclose(grid,m.joint(mu[::-1],theta).T,atol=1e-12)

    def test_innovacion(self):
        normal=m.State()
        a,d,_=m.update(normal,normal,1.,4,5,(.02,.03))
        self.assertGreater(a.mean,0)
        self.assertGreater(d.mean,0)
        with self.assertRaises(ValueError):
            m.update(a,d,1.,2,5,(.02,.03))

    def test_temporal_y_separacion(self):
        # J4 adelantada. Una etiqueta de J4 no puede alterar J3 aunque sea anterior.
        games=[Fixture('L','2026-09-'+day,j,'a','b') for j,day in
               ((2,'01'),(4,'05'),(3,'08'),(5,'15'),(6,'22'))]
        mu=(1.6,1.2)
        raw=m.sign_probs(m.capas.poisson(mu))
        base=Ref(mu,mu,raw,tuple(m.capas.leading(m.capas.poisson(mu),3)),'2026-08-31')
        config=dict(theta=.7,sigma_ataque=.04,sigma_defensa=.05)
        def run(change):
            outcomes={g:(1,0) for g in games}
            outcomes[games[1]]=change
            return [pred for g,pred,info in e.walk(dict.fromkeys(games,base),outcomes,config)]
        a,b=run((1,0)),run((6,3))
        for i in range(len(a)):
            for model in e.MODELS:
                if i>=3 and model=='X7.2':
                    self.assertFalse(np.allclose(a[i][model][1],b[i][model][1]))
                else:
                    np.testing.assert_array_equal(a[i][model][1],b[i][model][1])
                for mat,p in (a[i][model],b[i][model]):
                    self.assertAlmostEqual(p.sum(),1)
                    self.assertAlmostEqual(mat.sum(),1)
        np.testing.assert_allclose(a[0]['V2'][1],a[0]['X7.2'][1])

    def test_auc(self):
        w=e.auc_blocks(np.array([0,1,1,2]),np.array([True,False,True,False]),
                       np.array([.4,.2,.2,.3]),3)
        self.assertAlmostEqual(w.sum()/4,.625)

    def test_pareado(self):
        g=Fixture('L','2026-08-06',2,'a','b')
        mat=m.joint((1.5,1.),0)
        s,_=e.score(mat,m.sign_probs(mat),(1,1))
        result=list(e.aggregate([(g,(1,1),dict.fromkeys(e.MODELS,s))],'total'))
        for entry in result:
            if entry['metrica'] in ('precision_X','top3_sin_X','AUC_X'):
                self.assertEqual(entry['delta'],'')
            else:
                self.assertEqual(entry['remuestreos_validos'],10000)
                self.assertEqual(entry['ic025'],0)
                self.assertEqual(entry['ic975'],0)
