"""Integridad, orden temporal, perturbación de etiquetas y recuento de aciertos."""
import unittest, hashlib
from dataclasses import replace
from perfiles import (frozen, read, OUT, P3, matches, prepare, extra_features, Side, np, FINAL,
                      players_and_ball, collect, features, BASE)
from combinacion import choose, validate, CANDIDATES, windows
from datos import Match
from observaciones import Observation
from estabilidad import checks

class Verification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=matches()
        cls.r=read(OUT/'pronosticos.json')
        cls.log=read(OUT/'seleccion.json')
        cls.model=read(OUT/'modelo_v2.json')

    def test_integrity(self):
        self.assertEqual(frozen(),read(OUT/'integridad.json'))

    def test_single_finalist(self):
        self.assertEqual(len(self.log['candidatos']),len(CANDIDATES))
        self.assertEqual(sum(row['elegida'] for row in self.log['candidatos']),1)
        self.assertEqual(self.model['codigo'],self.log['candidatos'][0]['codigo'])
        self.assertEqual(self.model['entrenados'],10752)
        self.assertLess(self.model['entrenado_hasta'],FINAL)
        self.assertLess(len(self.model['variables']),25)

    def test_selection_by_previous_loss_only(self):
        losses={k:0. for k in CANDIDATES}
        total=0
        for i,fold in enumerate(self.log['cortes']):
            self.assertEqual(fold['validaciones_previas'],total)
            if i:self.assertEqual(choose(losses),fold['ganador_previo'])
            if fold['desde']==FINAL:
                self.assertFalse(fold['perdida'])
                continue
            self.assertLessEqual(fold['hasta_exclusivo'],FINAL)
            for k,x in fold['perdida'].items():losses[k]+=x
            total+=fold['n']
        self.assertEqual(total,4297)
        self.assertEqual(choose(losses),self.model['codigo'])

    def test_previous_keeper_and_release_date(self):
        ms=[Match('2026-08-%02d'%d,'L',('a','b'),(2,0),'test',d) for d in (1,2,3,4)]
        obs={0:(Side(.61,2,'k1',2,2),Side(.39,0,'k2',2,4)),
             1:(Side(.50,2,'k1',1,1),Side(.50,0,'k2',0,2)),
             2:(Side(.95,2,'new',20,20),Side(.05,0,'other',20,22))}
        series={'xg':{0:Observation((.8,.3),'2026-08-03','test',True)},'puerta':{}}
        a,t=extra_features(ms,series,obs)
        self.assertTrue(np.isnan(a['F'][:3]).all())
        self.assertTrue(np.isfinite(a['F'][3,0,0]))
        self.assertEqual(t[2][0]['portero_estimado'],'k1')
        self.assertEqual(t[2][1]['portero_estimado'],'k2')
        self.assertGreater(a['K'][2,1,0],0)
        self.assertLess(a['K'][2,0,0],0)
        self.assertGreater(a['P'][2,0,0],0)
        self.assertLess(a['P'][2,0,1],0)
        a2,_=extra_features(ms,series,{j:v for j,v in obs.items() if j<2})
        for k in a:np.testing.assert_allclose(a[k][:3],a2[k][:3],equal_nan=True)

    def test_own_goals_and_saves(self):
        obs,rows=players_and_ball(self.ms)
        own=0
        for i,items in obs.items():
            m=self.ms[i]
            if not m.panel:continue
            for side,p in enumerate(items):
                own+=m.score[side]-p.goals
                self.assertEqual(m.panel['autogoles'][side],m.score[side]-p.goals)
                if p.saves is not None:
                    self.assertEqual(p.saves+items[1-side].goals,p.faced)
                    self.assertEqual(p.faced,m.panel['real'][1-side][2])
        self.assertEqual(own,148)
        self.assertEqual(sum(r['actuaciones_coherentes'] or 0 for r in rows),2378)

    def test_perturb_december(self):
        # Se perturban el marcador y todas las señales en memoria después de leer las fuentes.
        ms=self.ms
        inputs=prepare(ms)
        modified=[replace(m,score=(8,6)) if m.score and m.day>=FINAL else m for m in ms]
        xx,prior=features(modified,BASE[0])
        for d in inputs[2].values():
            for arr in d.values():
                arr[[m.day>FINAL for m in ms]]=1.
        for arr in inputs[3].values():arr[[m.day>FINAL for m in ms]]=-1.
        model,preds,folds,ranking=validate(modified,(xx[:,:,:5],prior,*inputs[2:]))
        self.assertEqual(model['codigo'],self.model['codigo'])
        self.assertEqual(model['coef'],self.model['coef'])
        self.assertEqual(ranking,self.log['candidatos'])
        for i,r in zip(sorted(preds),self.r):
            if ms[i].day<=FINAL:
                np.testing.assert_allclose(preds[i]['seleccionada'],np.array(r['estimacion'])[:,0])

    def test_forecast_contract(self):
        self.assertEqual(len(self.r),1440)
        for row in self.r:
            self.assertLessEqual(row['corte_exclusivo'],row['fecha'])
            self.assertAlmostEqual(sum(row['probabilidad']),1,places=8)
            self.assertEqual(len(row['marcadores']),5)
            self.assertTrue(all(not h['ultimo_partido'] or h['ultimo_partido']<row['fecha']
                            for h in row['historial']))

    def test_counts_by_fixture(self):
        checks()
        result=read(OUT/'comparacion.json')
        self.assertEqual([v['n'] for v in result.values()],[92,251,1320])
        for sample,d in result.items():
            for k in ('V2','Combinada','Completa'):
                diff=d['diferencias'][k+' vs '+d['referencia']]
                self.assertAlmostEqual(diff['ganados']-diff['perdidos'],d['n']*diff['metricas']['top3'][0])

if __name__=='__main__':unittest.main(verbosity=2)
