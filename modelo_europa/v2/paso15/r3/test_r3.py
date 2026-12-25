"""Controles sintéticos sin tocar el registro, la aplicación ni las muestras reales."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import numpy as np
from . import dixon_coles as dc, entrenar as e
from .. import capas as c


def game(i):
    return dc.Fixture("L",f"2026-10-{i:02}",i,"A","B")


def frozen():
    mu=(1.8,.8)
    uefa=(1.6,1.05)
    return dc.Ref(mu,uefa,tuple(dc.sign_probs(c.poisson(uefa))),tuple(c.leading(c.poisson(mu),3)),"2026-09-30")


class DixonColes(unittest.TestCase):
    def test_four_cells(self):
        mu=(1.8,.8)
        u=c.poisson(mu)
        rho=-.08
        b=dc.correct(mu,rho)
        factors=np.array([[1-1.8*.8*rho,1+1.8*rho],[1+.8*rho,1-rho]])
        np.testing.assert_allclose(b[:2,:2],u[:2,:2]*factors,atol=1e-15)
        np.testing.assert_array_equal(b[2:,:],u[2:,:])
        np.testing.assert_array_equal(b[:,2:],u[:,2:])
        self.assertAlmostEqual(b.sum(),1)
        self.assertAlmostEqual(dc.sign_probs(b)[1]-dc.sign_probs(u)[1],-2*rho*u[1,1])
        for axis in (0,1):
            np.testing.assert_allclose(u.sum(axis),b.sum(axis),atol=1e-15)

    def test_no_information(self):
        f=frozen()
        null=dc.fit(game(3),[dc.observation(game(2),f,(2,2))])
        self.assertEqual((null.rho,null.informative),(0.,0))
        (a,p,b,q),rho=dc.predict(f,null)
        np.testing.assert_array_equal(a,b)
        np.testing.assert_array_equal(p,q)
        self.assertEqual(tuple(c.leading(b,3)),f.top)

    def test_sign_and_optimum(self):
        f=frozen()
        for score,sign in [((1,1),-1),((0,0),-1),((1,0),1),((0,1),1)]:
            t=dc.observation(game(2),f,score)
            fitted=dc.fit(game(3),[t])
            self.assertEqual(np.sign(fitted.rho),sign)
            self.assertAlmostEqual(t.slope/(1+t.slope*fitted.rho),dc.PRECISION*fitted.rho)

    def test_uefa_branch_and_temperature(self):
        f=frozen()
        fitted=dc.fit(game(3),[dc.observation(game(2),f,(0,0))])
        (_,_,b,q),rho=dc.predict(f,fitted)
        raw=dc.sign_probs(dc.correct(f.uefa,rho))
        np.testing.assert_allclose(q,raw**1.25/np.sum(raw**1.25))
        self.assertFalse(np.allclose(q,c.calibrated(dc.sign_probs(b))))
        self.assertAlmostEqual(q.sum(),1.)

    def test_bounds(self):
        f=frozen()
        for request in (-2,2):
            (_,_,m,p),rho=dc.predict(f,dc.Fit(request,0,0,"",0))
            self.assertGreater(m.min(),0)
            self.assertGreater(p.min(),0)
            self.assertLess(abs(rho),abs(request))
        with self.assertRaises(ValueError):
            dc.correct(f.mu,10)

    def test_postponed_or_same_day(self):
        target=game(10)
        for g in (game(11),replace(target,week=1),replace(game(9),week=10),
                  replace(game(8),week=11),replace(target,league="X")):
            with self.assertRaises(ValueError):
                dc.fit(target,[dc.observation(g,frozen(),(0,1))])
        self.assertTrue(dc.eligible(target,replace(game(9),league="X",week=12)))

    def test_hold_out_entire_date(self):
        a=game(2)
        b=game(3)
        c1=replace(b,league="Otra")
        d=game(4)
        refs={g:frozen() for g in (a,b,c1,d)}
        labels={g:(0,0) for g in refs}
        original=e.walk(refs,labels)
        labels[b]=(1,0)
        labels[d]=(1,1)
        changed=e.walk(refs,labels)
        for idx in [1,2]:
            np.testing.assert_array_equal(original[idx][:3],changed[idx][:3])
            self.assertFalse(np.allclose(original[idx][3],changed[idx][3]))

    def test_decision(self):
        neutral=dict(lossMarcador=0,loss1x2=0,top3=0)
        self.assertEqual(e.decide(dict(diferencia=neutral)),[])
        for key in neutral:
            delta=dict(neutral)
            delta[key]=-1 if key=="top3" else 1
            self.assertEqual(e.decide(dict(diferencia=delta)),[key])

    def test_no_overwrite(self):
        with TemporaryDirectory() as tmp,patch.object(e,"OUT",Path(tmp)),patch.object(e,"evaluate") as run:
            with self.assertRaises(SystemExit):
                e.main()
            run.assert_not_called()
