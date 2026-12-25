"""Pruebas sintéticas sin red, calendario, ni registro real."""
from dataclasses import replace
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from . import datos as d, modelo as m, entrenar as e

def game(i):
    return d.Fixture('Liga',f'2026-10-{i:02}',i,'A','B')

def sheet(prefix,change=False):
    xi={prefix+str(i):pos for i,pos in enumerate([0,1,1,1,1,2,2,2,3,3,3])}
    if change:
        xi[prefix+'11']=xi.pop(prefix+'10')
    return d.Sheet(xi,{pid:pid for pid in xi},set(xi))

def ref():
    mu=(1.54,1.03)
    u=(1.48,1.12)
    return d.Ref(mu,u,tuple(d.sign_probs(d.c.poisson(u))),tuple(d.c.leading(d.c.poisson(mu),3)),'2026-09-30')

def history():
    return [d.Past(game(i),(sheet('a',i%2==1),sheet('b')),(i%2*3,1),ref() if i>1 else None)
            for i in range(1,12)]

class R2(unittest.TestCase):
    def test_cut_and_postponement(self):
        g=game(12)
        row=history()[-1]
        for other in (g,game(13),replace(g,week=1),replace(game(11),week=12),
                      replace(game(10),week=13),replace(game(1),league='Otra')):
            bad=[replace(row,game=other)]
            with self.assertRaises(ValueError):m.fit(g,bad)
            with self.assertRaises(ValueError):e.as_record(g,ref(),bad,{})
        self.assertTrue(g.prior(row.game))

    def test_estimation_and_threshold(self):
        past=history()
        self.assertFalse(m.fit(game(12),past[:-1]))
        fit=m.fit(game(12),past)
        self.assertEqual(set(fit),{('A','a10'),('A','a11')})
        self.assertEqual(fit['A','a11'][2:4],(5,5))
        self.assertGreater(fit['A','a11'][4],0)
        self.assertLess(fit['A','a10'][4],0)
        self.assertAlmostEqual(fit['A','a11'][5],0)

    def test_marginal_and_window(self):
        f=m.forms([sheet('x'),*[sheet('a') for _ in range(11)],sheet('a',True)])
        self.assertEqual(f.history,12)
        self.assertNotIn('x0',f.names)
        self.assertAlmostEqual(f.starters['a11'],1/sum(.72**i for i in range(12)))
        self.assertAlmostEqual(sum(f.starters.values()),11)
        self.assertTrue(all(len(set(x))==11 and 'a0' in x for x,_ in f.options))
        banned=m.forms([sheet('a'),sheet('a',True)],{'a11'})
        self.assertAlmostEqual(banned.starters['a10'],1)
        self.assertAlmostEqual(banned.starters['a11'],0)

    def test_mix(self):
        rates=(1.4,1.1)
        delta=np.array([[.1,-.1],[0,0]])
        correct=.25*d.c.poisson(np.exp(delta[0])*rates)+.75*d.c.poisson(rates)
        result=m.matrix(rates,delta,np.array([.25,.75]))
        np.testing.assert_allclose(result,correct,atol=1e-14)
        self.assertAlmostEqual(result.sum(),1.)

    def test_fallback(self):
        info,(a,p,b,q),_=e.as_record(game(3),ref(),history()[:2],{})
        self.assertEqual(info['modificado'],0)
        np.testing.assert_array_equal(a,b)
        np.testing.assert_array_equal(p,q)
        self.assertEqual(tuple(d.c.leading(b,3)),ref().top)

    def test_dates_and_treatment(self):
        past=history()
        fit=m.fit(game(12),past)
        info,(a,p,b,q),fs=e.as_record(game(12),ref(),past,fit)
        self.assertLess(info['ultimo_entrenamiento'],info['fecha'])
        self.assertEqual(info['modificado'],1)
        self.assertAlmostEqual(q.sum(),1.)
        self.assertAlmostEqual(b.sum(),1.)
        self.assertGreater(np.max(abs(q-p)),1e-6)
        with self.assertRaises(ValueError):m.scenarios(('A','B'),fs,fit,[sheet('a').xi]*2)
        self.assertEqual(m.scenarios(('A','B'),[fs[0],fs[0]],fit)[2],0)

    def test_score_and_sheet_withheld(self):
        past=history()
        target=game(12)
        outcomes={x.game:x.goals for x in past}
        sheets={x.game:x.squads for x in past}
        refs={x.game:x.base for x in past if x.base}
        refs[target]=ref()
        def check(result,change):
            result=e.walk(refs,{**outcomes,target:result},{**sheets,target:(sheet('a',change),sheet('b'))})
            return result[2][-1],result[3][-1],result[0][-1]['real']
        a,p,y=check((0,0),False)
        b,q,z=check((4,1),True)
        self.assertNotEqual(y,z)
        np.testing.assert_array_equal(a,b)
        np.testing.assert_array_equal(p,q)

    def test_metrics(self):
        f=ref()
        mtx=d.c.poisson(f.mu)
        p=np.array(d.c.calibrated(f.raw))
        for y,idx in [((2,0),0),((1,1),1),((0,3),2)]:
            stats=e.metrics(mtx,p,y)
            self.assertAlmostEqual(stats['loss1x2'],-np.log(p[idx]))
            self.assertAlmostEqual(stats['lossMarcador'],-np.log(mtx[y]))
            self.assertEqual(stats['top3'],int(y in f.top))
        blocks={'a':[np.zeros(6)],'b':[np.zeros(6)]*2}
        self.assertEqual(e.boot(blocks)['top3'],[0.,0.])

    def test_no_overwrite(self):
        with TemporaryDirectory() as tmp,patch.object(e,'OUT',Path(tmp)),patch.object(e,'evaluate') as run:
            with self.assertRaises(SystemExit):e.main()
            run.assert_not_called()
