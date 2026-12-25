"""Controles de causalidad temporal, cobertura y recomputación independiente del top 3."""
import unittest, csv
from dataclasses import replace
from comparar import *
from datos import Match

class TestBloques(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games=matches()
        cls.series,_=collect(cls.games)
        cls.models=read(OUT/'modelos.json')
        cls.summary=read(OUT/'comparacion.json')
        cls.pred=read(OUT/'pronosticos.json')

    def test_integridad(self):
        self.assertEqual(integrity(),read(OUT/'integridad.json'))

    def test_fuentes(self):
        for k,n in zip(SIGNALS,(1047,1410)):
            current=[v for i,v in self.series[k].items() if self.games[i].season==2026]
            self.assertEqual(len(current),n)
            if k=='xg':self.assertTrue(all(v.dated for v in current))
            self.assertTrue(all(inv.pair(v.values,k=='puerta') for v in current))

    def test_senales_separadas(self):
        for k in SIGNALS:
            model=self.models[k]
            self.assertEqual(model['variables'][:5],self.models['base']['variables'])
            self.assertEqual(model['variables'][5:],[k+'_favor',k+'_contra_rival'])
            self.assertLess(model['ultimo_entrenado'],FINAL)
            self.assertEqual(model['entrenados'],10752)
            self.assertEqual(model['validacion'],4297)

    def test_cortes(self):
        for k,log in read(OUT/'validacion.json').items():
            acc=np.zeros(len(log['candidatas']))
            for j,fold in enumerate(log['cortes']):
                self.assertLessEqual(fold['fin_exclusivo'],FINAL)
                if j>0:self.assertEqual(fold['elegida_antes'],log['candidatas'][int(acc.argmin())])
                acc+=fold['perdida_acumulada_del_bloque']
            if k!='base':
                self.assertEqual(log['candidatas'][int(acc.argmin())],
                    [self.models[k]['ventana'],self.models[k]['ajuste_rival_localia']])

    def test_fecha_revision_y_jornada(self):
        ms=[Match('2026-08-%02d'%day,'Liga',('a','b'),(1,1),'test',w)
            for day,w in [(1,1),(2,3),(3,2),(4,2),(5,4)]]
        sig={0:Observation((1.,2.),'2026-08-03','test',True),
             1:Observation((3.,4.),'2026-08-02','test',True)}
        x=features(ms,300)[0]
        block,trace=blocks(ms,x,sig,'xg')
        self.assertEqual([h[0][0] for h in trace],[0,0,0,1,2])
        self.assertTrue(np.isnan(block[10,True][:3]).all())

    def test_prediccion_cronologica(self):
        self.assertEqual(len(self.pred),1440)
        for row in self.pred:
            for k in LABELS:
                h=row[k]
                self.assertLessEqual(h['entrenado_antes_de'],row['fecha'])
                self.assertAlmostEqual(sum(h['probabilidad']),1,places=9)
                self.assertEqual(len(h['marcadores']),5)
                for obs in h.get('historial',[]):
                    if obs['partidos']>0:
                        self.assertLess(obs['ultima_disponibilidad'],row['fecha'])
                        self.assertLess(obs['ultimo_partido'],row['fecha'])

    def test_perturbacion_diciembre(self):
        # Alterar resultados y estadísticas solo en memoria. El primer día de diciembre
        # debe ser idéntico y los modelos ajustados deben conservar coeficientes y selección.
        ms=[replace(m,score=(8,6)) if m.score and m.day>=FINAL else m for m in self.games]
        x,prior=features(ms,300)
        old={(r['liga'],r['fecha'],r['local'],r['visita']):r for r in self.pred}
        for k in SIGNALS:
            s={i:(replace(o,values=(13,16)) if ms[i].day>=FINAL else o)
               for i,o in self.series[k].items()}
            z,_=blocks(ms,x,s,k)
            model,pred,_=train(ms,x,prior,z,k)
            self.assertEqual(model,self.models[k])
            checked=0
            for i,(mu,cut,cfg) in pred.items():
                m=ms[i]
                if m.day>FINAL:continue
                v=old[m.league,m.day,m.panel['local'],m.panel['visita']][k]
                np.testing.assert_allclose(mu,np.array(v['estimacion'])[:,0],rtol=0,atol=1e-11)
                checked+=int(m.day==FINAL)
            self.assertGreater(checked,0)

    def test_top3_desde_marcadores(self):
        with (OUT/'por_partido.csv').open(encoding='utf-8-sig') as fp:
            data=list(csv.DictReader(fp,delimiter=';'))
        self.assertEqual(len(data),1320)
        for scope,r in self.summary.items():
            selected=[s for s in data if r['inicio']<=s['fecha']<=r['fin'] and s[r['referencia']]
                      and (not scope.endswith('con historial reciente') or s['historial_reciente']=='1')]
            self.assertEqual(len(selected),r['n'])
            for model,values in r['modelos'].items():
                hits=sum(s['final'] in s[model].split(' / ') for s in selected)
                self.assertEqual(hits,values['aciertos'][1])
            for d in r['diferencias']:
                self.assertAlmostEqual(d['ganados']-d['perdidos'],r['n']*d['cambio']['top3'][0])

if __name__=='__main__':unittest.main(verbosity=2)
