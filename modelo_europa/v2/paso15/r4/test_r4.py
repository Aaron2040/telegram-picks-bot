"""Pruebas sintéticas sin abrir las previas ni el registro de producción."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dataclasses import replace
import numpy as np
from . import auditar as audit,ajuste as a,motor as m,evaluar as e
from .. import capas as c
from ..r2.datos import Fixture,Ref,sign_probs


def game(i):
    return Fixture("Liga",f"2026-10-{i:02}",i,"A","B")


def ref():
    u=(1.7,1.05);base=(1.45,1.1)
    return Ref(base,u,tuple(sign_probs(c.poisson(u))),tuple(c.leading(c.poisson(base),3)),"2026-09-30")


def example():
    beta=np.zeros(12)
    beta[8:]=[.2,-.15,-.65,.5]
    return a.Rates(beta,np.exp(a.DESIGN@beta).reshape(8,3,3)*a.LENGTHS[:,None,None]/92,a.LENGTHS/92)


class Secuencia(unittest.TestCase):
    def test_minute(self):
        self.assertEqual(a.slot(*audit.clock("45'+6'")),45)
        self.assertEqual(a.slot(*audit.clock("46'")),46)
        self.assertEqual(a.slot(*audit.clock("90'+10'")),91)
        self.assertEqual([m.minute(t) for t in [44,45,46,90,91]],["45","45+","46","90","90+"])
        with self.assertRaises(ValueError):audit.clock("48'+2'")

    def test_bench(self):
        card=dict(equipo="t",jugadores={"j":dict(equipo="t",titular=False,entra=False,sale=False,rojas=1)},
                  eventos=[dict(orden=8,tipo="Red Card",reloj="77'",equipo="t",ids=["j"])])
        status=lambda:audit.dismissal(card,"j","t","77'")
        self.assertEqual(status(),"suplente sin participación")
        card["jugadores"]["j"].update(titular=True)
        self.assertEqual(status(),"campo")
        card["jugadores"]["j"]["sale"]=True
        card["eventos"].append(dict(orden=6,tipo="Substitution",reloj="61'",equipo="t",ids=["k","j"]))
        self.assertEqual(status(),"ya sustituido")

    def test_state(self):
        obs=a.features((2.,1.),[[1,0,0,0,0],[3,0,1,1,0],[8,0,2,0,1]])
        self.assertAlmostEqual(obs[0].sum(),3.)
        self.assertEqual(obs[1,0,1,1],1)
        self.assertEqual(obs[2,0,2,1],1)
        self.assertEqual(obs[1,0,0,2],1)
        with self.assertRaises(ValueError):
            a.features((2.,1.),[[20,0,0,1,0],[2,0,1,0,0]])

    def test_future(self):
        first=game(2)
        same=replace(game(3),league="Otra")
        postponed=replace(game(2),week=4,home="C")
        fixtures={g:ref() for g in [first,same,game(3),postponed,game(5)]}
        history={g:[] for g in fixtures}
        before,cuts=a.walk(fixtures,history)
        history[game(3)]=[[6,0,0,1,0],[30,0,1,0,1]]
        after,_=a.walk(fixtures,history)
        for (g,old,k),(_,new,_) in zip(before,after):
            if g.day<=game(3).day:np.testing.assert_array_equal(old.beta,new.beta)
            else:self.assertFalse(np.allclose(old.beta,new.beta))
            if g==game(3):self.assertEqual(cuts[k]["anteriores"],1)
            self.assertLess(cuts[k]["hasta"],g.day)
            self.assertLess(cuts[k]["jornada_liga"],g.week)

    def test_neutral(self):
        params=a.fit(np.zeros((3,8,3,3)))
        grids,stages,_=m.propagate([ref().mu,ref().uefa],(.08,.12),params)
        for grid,mu in zip(grids,[ref().mu,ref().uefa]):
            np.testing.assert_allclose(grid,c.poisson(mu),rtol=0,atol=1e-13)
        self.assertAlmostEqual(stages[3].sum(axis=1)@c.AX,ref().mu[0]/2)

    def test_red_consequences(self):
        grids,_,_=m.propagate([(1.4,1.4)],(.8,0.),example())
        self.assertGreater(grids[0].sum(axis=0)@c.AX,grids[0].sum(axis=1)@c.AX)
        flipped,_,_=m.propagate([(1.4,1.4)],(0.,.8),example())
        np.testing.assert_allclose(grids[0],flipped[0].T,atol=1e-13)

    def test_sample(self):
        mu=(1.7,1.2);red=(.13,.1)
        mat,_,_=m.propagate([mu],red,example())
        count,time,traces,_=m.simulate(mu,red,example(),71,keep=30)
        self.assertLess(abs(count/m.SIZE-mat[0]).max(),.005)
        self.assertGreater(time[:,45].sum(),0)
        self.assertGreater(time[:,91].sum(),0)
        for trace in traces:
            slots=[t[0] for t in trace]
            self.assertEqual(slots,sorted(slots,key=lambda x:float(x.rstrip("+"))+.5*int("+" in x)))
        with self.assertRaises(ValueError):m.simulate(mu,red,example(),1,size=100001)

    def test_pre_match(self):
        meta,pair,*_=e.describe((game(2),ref(),(.11,.09),example(),3,47))
        self.assertNotIn("real",meta)
        self.assertAlmostEqual(sum(pair[3]),1)
        self.assertAlmostEqual(pair[2].sum(),1)
        with self.assertRaises(ValueError):
            e.describe((game(2),replace(ref(),through=game(2).day),(.11,.09),example(),3,47))

    def test_no_overwrite(self):
        with TemporaryDirectory() as tmp,patch.object(e,'OUT',Path(tmp)),patch.object(e,'evaluate') as run:
            with self.assertRaises(SystemExit):e.main()
            run.assert_not_called()

    def test_selection(self):
        d=dict(loss1x2=0.,lossMarcador=0.,top3=0.)
        self.assertEqual(e.decide(dict(diferencia=d)),[])
        for k in d:
            x=dict(d);x[k]=-1 if k=="top3" else 1
            self.assertEqual(e.decide(dict(diferencia=x)),[k])
