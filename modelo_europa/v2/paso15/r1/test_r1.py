"""Pruebas sintéticas. No abren el registro ni resultados de producción."""
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from . import evaluar as e, matriz as m
from .. import capas as c


class R1(unittest.TestCase):
    def setUp(self):
        self.base=c.poisson((1.54,1.01))
        self.p=np.array([.66,.14,.2])
        self.mu=np.array([[1.54,13,5,4,9,1,.1,2,3,1],[1.01,11,4,3,7,2,.1,2,2,1]])

    def test_identity(self):
        q,steps=m.unify(self.base,m.signs(self.base))
        self.assertEqual(steps,0)
        np.testing.assert_allclose(q,self.base,atol=1e-14)

    def test_constrained(self):
        q,steps=m.unify(self.base,self.p)
        self.assertGreater(steps,0)
        np.testing.assert_allclose(m.signs(q),self.p,atol=1e-13,rtol=0)
        self.assertEqual(c.leading(q,3),c.leading(self.base,3))
        self.assertAlmostEqual(float(q.sum()),1)
        self.assertTrue((q>0).all())

    def test_feasible_relative_entropy(self):
        # Perturbaciones factibles dentro del mismo signo no mejoran la solución.
        q,_=m.unify(self.base,self.p)
        loss=lambda x:np.sum(x*np.log(x/self.base))
        count=0
        for i in np.argsort(-q.ravel())[:14]:
            for j in np.argsort(-q.ravel())[:14]:
                if i==j or m.LABEL[i]!=m.LABEL[j]:continue
                trial=q.copy()
                trial.flat[i]-=.0001
                trial.flat[j]+=.0001
                if c.leading(trial,3)==c.leading(q,3):
                    count+=1
                    self.assertGreaterEqual(loss(trial)+1e-12,loss(q))
        self.assertGreater(count,10)

    def test_stress(self):
        rng=np.random.default_rng(77)
        for _ in range(220):
            mu=rng.uniform(.38,3.7,size=2)
            a=c.poisson(mu)
            p=c.calibrated(m.signs(c.poisson(mu*rng.uniform(.88,1.12,size=2))))
            q,_=m.unify(a,p)
            self.assertEqual(c.leading(q,3),c.leading(a,3))
            self.assertLess(max(abs(m.signs(q)-p)),m.TOL)

    def test_ties(self):
        base=c.poisson((1.,1.))
        q,_=m.unify(base,[.36,.28,.36])
        self.assertEqual(c.leading(base,3),c.leading(q,3))
        values=np.sort(q.ravel())[-4:]
        self.assertTrue(np.all(np.diff(values)>0))

    def test_market_sums(self):
        q,_=m.unify(self.base,self.p)
        v=m.Forecast(q,0).panel()
        self.assertAlmostEqual(v["mas25"]+v["menos25"],1)
        self.assertAlmostEqual(v["ambos"]+v["no_ambos"],1)
        self.assertAlmostEqual(v["menos25"],sum(q[i,j] for i in range(3) for j in range(3-i)))
        self.assertAlmostEqual(v["ambos"],1-q[0,:].sum()-q[:,0].sum()+q[0,0])
        self.assertEqual(len(v["marcadores"]),5)
        for x in v["marcadores"]:
            self.assertEqual(x["probabilidad"],q[x["local"],x["visita"]])

    def test_scenes(self):
        q,_=m.unify(self.base,self.p)
        f=m.Forecast(q,0)
        sample=f.draws(995)
        for i in (1,2,100,7441,100000):
            counts=f.scene(995,i,self.mu)
            np.testing.assert_array_equal(counts[:,0],sample[i-1])
            self.assertTrue((counts[:,0]<=counts[:,2]).all())
            self.assertTrue((counts[:,2]<=counts[:,1]).all())
            np.testing.assert_array_equal(counts[:,9],counts[::-1,2]-counts[::-1,0])
        with self.assertRaises(ValueError):f.draws(42,100001)
        with self.assertRaises(ValueError):f.scene(42,0,self.mu)

    def test_no_labels(self):
        from ..r2.datos import Ref,Fixture
        target=Fixture("A","2026-11-02",6,"Local","Visita")
        ref=Ref(tuple(self.mu[:,0]),(1.,1.),tuple(self.p),tuple(c.leading(self.base,3)),"2026-11-01")
        row,pair,freq,view=e.describe(target,ref,23,self.mu)
        self.assertNotIn("real",view)
        self.assertNotIn("real",row)
        self.assertEqual(freq.sum(),100000)
        first=e.common.compare(row,pair,(1,1))
        second=e.common.compare(row,pair,(0,4))
        self.assertEqual(first["r_marcadores"],second["r_marcadores"])
        self.assertNotEqual(first["r_lossMarcador"],second["r_lossMarcador"])
        with self.assertRaises(ValueError):
            e.describe(Fixture("A",ref.through,6,"Local","Visita"),ref,23,self.mu)

    def test_rejection_and_no_overwrite(self):
        delta=dict(loss1x2=0,lossMarcador=0,top1=0,top3=0)
        self.assertEqual(e.decide(dict(diferencia=delta)),[])
        for key in delta:
            trial=dict(delta)
            trial[key]=1e-6 if key.startswith("loss") else -1
            self.assertEqual(e.decide(dict(diferencia=trial)),[key])
        with TemporaryDirectory() as tmp,patch.object(e,"OUT",Path(tmp)),patch.object(e,"evaluate") as run:
            with self.assertRaises(SystemExit):e.main()
            run.assert_not_called()

    def test_bad_inputs(self):
        for bad in [[0.,.5,.5],[.3,.2,.4],[np.nan,.4,.6]]:
            with self.assertRaises(ValueError):m.unify(self.base,bad)
