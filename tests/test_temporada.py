"""Aislamiento temporal, cantidades exactas y umbrales de la Mini App."""
from pathlib import Path
import unittest,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
import temporada as t
import indicadores as ind
import evaluar_temporada as ev
import previa_sim as engine
from tools import admin_lab as lab

class TestTemporada(unittest.TestCase):
    def test_prior_dates_and_rounds(self):
        days=np.array(['2026-08-01','2026-08-08','2026-08-15','2026-08-07','2026-08-07','2026-08-08'])
        weeks=np.array([1,1,1,2,4,4])
        leagues=np.array(['L','L','L','L','Z','Z'])
        mask=t.chronological_mask(days,weeks,leagues,np.ones(6,bool),'2026-08-08',2,'L')
        np.testing.assert_array_equal(mask,[True,False,False,False,True,False])

    def test_previous_only(self):
        rows=[]
        rng=np.random.default_rng(405)
        for j in range(2,6):
            for i in range(25):
                x=rng.normal(size=(2,267))
                x[:,1:11]=0;x[:,1]=1;x[:,0]=[1,0]
                g=dict(fecha='2026-08-0'+str(j),jornada=j,liga='L',real=rng.poisson(t.START).tolist())
                rows.append((g,x,t.START.copy(),{}))
        original=t.walk(rows)
        for i in range(75,100):rows[i][0]['real']=np.full((2,10),7).tolist()
        changed=t.walk(rows)
        for i in range(100):np.testing.assert_allclose(original[i],changed[i])
        self.assertEqual(rows[-1][3]['entrenamiento'],75)

    def test_over_under_and_exact(self):
        sim=np.ones((10,2,10),int)
        sim[:3,1,0]=3
        sim[:,0,3]=5
        sim[:,1,3]=5
        sim[:4,1,3]=4
        data={e['stat']:e for e in ind.breakdown(sim) if e['side']==2}
        self.assertEqual(len(data),10)
        item=data[0]
        self.assertEqual((item['line'],item['over'],item['lineHits']),(2.5,False,7))
        self.assertTrue(ind.meets(2,item))
        self.assertFalse(ind.meets(3,item))
        item=data[3]
        self.assertEqual((item['line'],item['over'],item['lineHits']),(9.5,True,6))
        self.assertFalse(ind.meets(9,item))
        self.assertTrue(ind.meets(11,item))
        self.assertNotEqual(item['option'],11)
        for item in ind.breakdown(sim):
            self.assertEqual(item['lineHits'],sum(ind.meets(ind.observed(r,item),item) for r in sim))

    def test_review(self):
        g={'acta':{'differences':[[1,5,'different']]}}
        self.assertFalse(ev.valid(g,dict(side=2,stat=5)))
        self.assertFalse(ev.valid(g,dict(side=1,stat=5)))
        self.assertTrue(ev.valid(g,dict(side=0,stat=5)))

    def test_snapshot(self):
        if not lab.snapshot().exists():self.skipTest('Sin archivo de la temporada')
        user={'id':8}
        data=lab.payload('/modelo/datos',user,8)
        if not data.get('validacionMovil'):self.skipTest('Sin evaluación desde J2')
        rep=data['validacionMovil']
        total=rep['temporada']
        played=[g for g in data['games']+data['calendario'] if g['real'] and g['jornada']>=2]
        import json
        extras={g['key'] for g in played if g.get('finalESPN')}
        pending={g['key'] for g in json.loads(lab.snapshot().read_bytes())['games'] if g['real'] is None}
        # Un partido puede haber salido de programados antes de entrar al historial.
        if extras - pending:
            seals=lab.registro.wide(lab.registro.records())
            for g in played:
                if g['key'] not in extras - pending:continue
                b=seals[lab.registro.gid(g)]
                self.assertEqual(tuple(b['partido']),lab.registro.ident(g))
                self.assertLess(lab.registro.parse(b['emitido']),lab.registro.parse(b['inicio']))
                self.assertEqual(g['v2']['probabilidad'],b['V2_cal']['probabilidad'])
                self.assertEqual(g['v2']['estimacion'],b['V2']['estimacion'])
                self.assertTrue(g['finalESPN'])
        self.assertEqual(total['n']+len(extras),len(played))
        self.assertEqual(total['n'],sum(x['n'] for x in rep['ligas'].values()))
        self.assertEqual(total['top3'],sum(x['top3'] for x in rep['jornadas'].values()))
        target=next(g for g in data['calendario'] if g['jornada']==2)
        row=lab.payload('/modelo/partido/'+target['key'],user,8)
        profile=row['movil']
        self.assertLess(profile['hasta'],row['fecha'])
        for p in [profile,profile['ensayo']]:
            key=p['key']
            picks=lab.payload('/modelo/jugadores/'+key,user,8)
            self.assertEqual(len(picks['totals']),30)
            for event in picks['totals']:
                self.assertGreaterEqual(event['lineHits'],event['n']/2)
                self.assertTrue(event['line']%1==.5)
            score=p['marcadores'][0]
            route='/modelo/escena/'+key+'/'+str(score['escenario'])
            sample=lab.payload(route,user,8)['counts']
            self.assertEqual([x[0] for x in sample],[score['local'],score['visita']])
            with self.assertRaises(ValueError):lab.payload(route,user,10)
