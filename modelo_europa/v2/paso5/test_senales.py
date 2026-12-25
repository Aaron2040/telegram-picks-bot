"""Pruebas temporales y contables. Únicamente datos en memoria o copias de lectura."""
import unittest
from dataclasses import replace
from entrenamiento import train_goals,train_statistics
from evaluacion import count_metrics
from senales import *
from datos import Match

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=matches()
        cls.p=read(OUT/'previsiones_auditoria.json')
        cls.s=read(OUT/'comparacion.json')
        cls.v=read(OUT/'validacion.json')

    def test_integridad(self):
        self.assertEqual(safeguard(),read(OUT/'integridad.json'))

    def test_eventos_informados_posteriormente(self):
        ms=[Match('2026-09-0'+str(i),'A',('a','b'),(1,1),'test',j)
            for i,j in ((1,1),(2,3),(3,2),(4,2),(5,4))]
        def obs(sh,st):
            return dict(shots=sh,xg=2.,stamp=st,corners=4,pos=.6,vert=3.,acc=.75,front=2,center=3,mid=3,wide=2)
        src={0:[obs(10,'2026-09-03'),obs(12,'2026-09-03')],
             1:[obs(20,'2026-09-02'),obs(30,'2026-09-02')]}
        z,h=historical_signals(ms,src)
        self.assertTrue(np.isnan(z['Q'][:3]).all())
        self.assertTrue(np.isfinite(z['Q'][3]).all())
        self.assertEqual(h[3][0]['presion'],1)
        self.assertEqual(h[4][0]['presion'],2)
        self.assertAlmostEqual(z['P'][3,0,0],10)
        # En un duelo repetido A remató 10 y B recibió esos mismos 10, y viceversa.
        self.assertAlmostEqual(z['P'][3,0,1],10)
        self.assertAlmostEqual(z['P'][3,1,1],12)
        for k in ('Q','P','T'):self.assertTrue(np.isnan(z[k][0]).all())

    def test_cortes_y_bloques(self):
        self.assertEqual(sum(f['n'] for f in self.v['cortes']),4297)
        self.assertEqual(max(f['hasta_exclusivo'] for f in self.v['cortes']),FINAL)
        best=min(LABELS,key=lambda k:sum(f['perdidas'][k] for f in self.v['cortes']))
        self.assertEqual(best,self.v['ganador'])
        self.assertEqual(len(EXTRA['T']),6)
        self.assertTrue(set(EXTRA['T']).isdisjoint({*EXTRA['Q'],*EXTRA['P']}))
        model=read(OUT/'modelo_v2.json')
        self.assertEqual(model['variante'],best)
        self.assertEqual(model['goles']['entrenados'],10752)
        self.assertEqual(set(model['estadisticas']),set(MARKETS[1:]))
        self.assertTrue(all(t['corte_exclusivo']==FINAL for t in model['estadisticas'].values()))

    def test_comparacion_top3(self):
        with (OUT/'partidos.csv').open(encoding='utf-8-sig') as fp:
            rows=list(csv.DictReader(fp,delimiter=';'))
        for sample,d in self.s.items():
            group=[r for r in rows if r[d['referencia']] and d['inicio']<=r['fecha']<=d['fin']]
            self.assertEqual(len(group),d['n'])
            for key,scores in d['modelos'].items():
                self.assertEqual(sum(r['final'] in r[key].split(' / ') for r in group),scores['aciertos'][1])
                self.assertEqual(sum(r['final']==r[key].split(' / ')[0] for r in group),scores['aciertos'][0])

    def test_conteo_por_equipo(self):
        ms=[m for m in self.ms if m.panel and m.score and m.week>=2]
        frames=[r for r in self.p if r['fecha']<=FREEZE]
        self.assertEqual(len(ms),len(frames))
        for name,d in self.s.items():
            ref=d['referencia']
            tag='movil' if ref=='Híbrido J2' else 'hibrido'
            pairs=[(m,r) for m,r in zip(ms,frames) if d['inicio']<=m.day<=d['fin'] and m.panel[tag].get('probabilidad')]
            self.assertEqual(len(pairs),d['n'])
            real=np.array([m.panel['real'] for m,r in pairs])
            for k,v in d['modelos'].items():
                pred=np.array([m.panel[tag]['medias'] if k==ref else r[k]['estimacion'] for m,r in pairs])
                for ix,metric in enumerate(MARKETS):
                    x=v['por_equipo'][metric]
                    self.assertEqual(x['exactos'],int(np.sum((pred[:,:,ix]+.5).astype(int)==real[:,:,ix])))
                    self.assertAlmostEqual(x['mae'],abs(pred[:,:,ix]-real[:,:,ix]).mean())
                    self.assertEqual(x['total_exacto'],int(np.sum((pred[:,:,ix].sum(1)+.5).astype(int)==real[:,:,ix].sum(1))))

    def test_proyecciones(self):
        rows=read(OUT/'pronosticos.json')
        self.assertEqual(len(rows),1440)
        for r in rows:
            self.assertAlmostEqual(sum(r['probabilidad']),1)
            self.assertLessEqual(r['corte'],r['fecha'])
            self.assertTrue(all(not h['ultima_fecha'] or h['ultima_fecha']<r['fecha'] for h in r['historial']))
            for i,team in enumerate(r['estimacion']):
                self.assertEqual(len(team),10)
                self.assertGreaterEqual(min(team),0)
                self.assertLessEqual(team[2]+team[8],team[1]+1e-9)
                self.assertLessEqual(team[9],r['estimacion'][1-i][2])

    def test_perturbar_diciembre(self):
        # Fechas futuras alteradas tras validar el archivo original, sin escribir las etiquetas.
        d=prepare(self.ms)
        ix=[m.day>FINAL for m in self.ms]
        for k in ('Q','P','T'):d[3][k][ix]=1.2
        alt=[replace(m,score=(7,7),panel={**m.panel,'real':[[7,20,9,12,30,6,2,2,1,2]]*2})
                if m.panel and m.day>=FINAL and m.score else m for m in self.ms]
        x,prior=features(alt,300)
        data=(x[:,:,:5],prior,*d[2:])
        goals,models,val=train_goals(alt,data)
        stats,fitted=train_statistics(alt,data)
        self.assertEqual(val['ganador'],self.v['ganador'])
        self.assertEqual(val['orden'],self.v['orden'])
        model=read(OUT/'modelo_v2.json')
        self.assertEqual(models[val['ganador']]['coef'],model['goles']['coef'])
        self.assertEqual(fitted[val['ganador']],model['estadisticas'])
        for i,r in zip(sorted(goals['BT']),self.p):
            if r['fecha']>FINAL:continue
            for k in LABELS:
                mu=np.column_stack([goals[k][i][1],stats[k][i]])
                np.testing.assert_allclose(mu,r[k]['estimacion'],atol=1e-10,rtol=0)
if __name__=='__main__':unittest.main(verbosity=2)
