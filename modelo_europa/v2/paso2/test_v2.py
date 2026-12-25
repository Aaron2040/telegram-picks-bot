"""Pruebas aisladas, sin llamadas al bot ni cambios en el modelo existente."""
import hashlib
import json
import unittest
from copy import deepcopy
from pathlib import Path
import numpy as np
from datos import matches,HERE,START,FINAL,SNAP
from nucleo import features,poisson,outcome,top,develop,HALVES,output
from evaluar import OUT
from mercados import offers,key,line

def load(f):
    return json.loads(f.read_bytes())


class Control(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=matches()
        cls.ev=load(OUT/'evaluacion.json')
        cls.pred=load(OUT/'pronosticos.json')
        cls.ref=load(HERE/'referencia_betfair.json')
        cls.markets=load(OUT/'lineas.json')
        cls.g=next(m.panel for m in cls.ms if m.panel and m.panel['local']=='Hull' and m.panel['visita']=='Liverpool')
        cls.market=next(e for e in cls.ref['eventos'] if key(e)==key(cls.g))
        cls.sample=next(e for e in cls.pred if key(e)==key(cls.g))

    def test_no_project_changes(self):
        protected=load(HERE/'proteccion.json')
        for f,sha in protected.items():
            self.assertEqual(hashlib.sha256((HERE/f).read_bytes()).hexdigest(),sha,f)

    def test_holdout(self):
        model=load(OUT/'modelo.json')
        self.assertLess(model['ultimo_entrenado'],FINAL)
        self.assertLess(len(model['variables']),25)
        self.assertEqual(model['entrenados'],sum(m.day<FINAL and m.score is not None for m in self.ms))
        self.assertEqual(model['snapshot'],hashlib.sha256(SNAP.read_bytes()).hexdigest())
        for f in load(OUT/'seleccion.json')['validacion']:
            self.assertLessEqual(f['hasta_exclusivo'],FINAL)

    def test_perturb_all_december_labels(self):
        old=load(OUT/'modelo.json')
        changed=[deepcopy(m) if m.day>=FINAL else m for m in self.ms]
        for m in changed:
            if m.day>=FINAL and m.score is not None:m.score=(8,7)
        model,pred,_=develop(changed,{k:features(changed,k) for k in HALVES})
        for k in ('config','coef','center','sd','ultimo_entrenado','log_loss_validacion'):
            self.assertEqual(model[k],old[k])
        original={key(p):p for p in self.pred}
        first=min(m.day for m in self.ms if m.score and m.day>=FINAL)
        for i,(mu,cut,cfg) in pred.items():
            if self.ms[i].day<=first:
                np.testing.assert_allclose(mu,np.array(original[key(self.ms[i].panel)]['estimacion'])[:,0])

    def test_no_same_match_and_same_day(self):
        games=[m for m in self.ms if m.league=='Premier League' and m.panel and m.score]
        a,b=features(games,150)
        changed=deepcopy(games)
        for m in changed:
            if m.day==games[33].day:
                m.score=(11,12)
                m.starters=(None,None)
        x,y=features(changed,150)
        idx=[i for i,m in enumerate(games) if m.day<=games[33].day]
        np.testing.assert_allclose(a[idx],x[idx],equal_nan=True)
        np.testing.assert_allclose(b[idx],y[idx])
        self.assertFalse(np.allclose(a[-1],x[-1],equal_nan=True))

    def test_comparison_and_interval(self):
        for name,n in [('Diciembre',251),('Desde J2',1320),('Híbrido reciente',92)]:
            rep=self.ev[name]
            self.assertEqual(rep['n'],n)
            self.assertIn('Frecuencias',rep['modelos'])
            for m in rep['modelos'].values():
                self.assertEqual(sum(b['n'] for b in m['calibracion']),n)
                self.assertLessEqual(m['aciertos'][0],m['aciertos'][1])
            for other,items in rep['diferencias'].items():
                for k,(v,lo,hi) in items.items():
                    self.assertLessEqual(lo,hi)
                    self.assertAlmostEqual(v,rep['modelos']['V2']['metricas'][k]-rep['modelos'][other]['metricas'][k])

    def test_output(self):
        self.assertEqual(len(self.pred),1440)
        self.assertEqual(len(set(key(p) for p in self.pred)),1440)
        for p in self.pred:
            self.assertAlmostEqual(sum(p['probabilidad']),1.)
            self.assertEqual(len(p['marcadores']),5)
            self.assertTrue(p['entrenado_antes_de']<=p['fecha'])
            self.assertTrue(all(0<=x<=1 for x in p['probabilidad']))

    def test_missing_market_or_incorrect_fixture(self):
        for ref in (None,dict(self.market,fecha='2026-12-25'),dict(self.market,liga='Otra'),
                    dict(self.market,local=self.g['visita'],visita=self.g['local'])):
            self.assertEqual(offers(self.sample,self.g,ref,'2026-12-23'),[])
        self.assertEqual(offers(self.sample,self.g,self.market,self.g['fecha']),[])
        self.assertEqual(offers(self.sample,dict(self.g,real=[[0],[1]]),self.market,'2026-12-23'),[])

    def test_verified_lines_only(self):
        refs={key(r):r for r in self.ref['eventos']}
        self.assertEqual(len(self.markets),120)
        for g in self.markets:
            for r in g['mercados']:
                source=refs[key(g)]
                self.assertEqual(source['url'],g['enlace'])
                self.assertNotIn('expuls',r['seleccion'])
                self.assertEqual(r['destacada'],r['probabilidad']>=.70)
                name={'1X2':'signo','Doble oportunidad':'doble','Goles':'goles','Córners':'corners','Ambos marcan':'ambos'}[r['mercado']]
                self.assertTrue(source[name])
                if r['linea'] is not None:self.assertIn(r['linea'],source[name]['vista'])

    def test_reprice_at_actual_goal_line(self):
        records=[]
        for threshold in [1.5,2.5,3.5]:
            r=dict(self.market,goles={'linea':threshold,'vista':[threshold]})
            item=next(x for x in offers(self.sample,self.g,r,'2026-12-23') if x['mercado']=='Goles')
            p=item['probabilidad']
            records.append(p if item['seleccion'].startswith('+') else 1-p)
        self.assertGreater(records[0],records[1])
        self.assertGreater(records[1],records[2])
        with self.assertRaises(ValueError):line({'linea':2.5,'vista':[3.5]})
        with self.assertRaises(ValueError):line({'linea':2,'vista':[2]})

    def test_no_rounding_to_corner_line(self):
        ref=dict(self.market,corners={'linea':10.5,'vista':[10.5]})
        self.assertFalse(any(e['mercado']=='Córners' for e in offers(self.sample,self.g,ref,'2026-12-23')))


if __name__=='__main__':unittest.main(verbosity=2)
