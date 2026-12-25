"""Invariantes del entrenamiento temporal y del panel de previas."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys, unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
import hibrido as hybrid
import previa_equipos as teams
import previa_fuentes as pf
import previa_sim as engine
from tools import admin_lab as lab

def fixture():
    return dict(liga='Liga',jornada=15,fecha='2026-12-10',local='C',visita='B')

def base():
    mu=[[1.2,11,4,5,9,2,.1,2,2,3],[1.,10,4,4,11,1,.2,2,2,2.8]]
    cups=np.array(mu)
    cups[0,0]=1.45
    cups[:,1]=17
    return dict(estimacion=mu,copas=dict(estimacion=cups.tolist(),hasta='2026-09-01'),key='g12')

class TestHybrid(unittest.TestCase):
    def test_indirect_and_annual_limit(self):
        h=defaultdict(list)
        teams.record(h,'2025-12-09','C','B',0,3,'Otra')
        teams.record(h,'2026-12-10','B','C',2,1,'Otra')
        teams.record(h,'2026-12-08','C','B',0,1,'Liga',week=15)
        self.assertEqual(teams.reference(fixture(),h)['tipo'],'ninguno')
        teams.record(h,'2026-11-01','A','B',2,0,'Liga',week=10)
        teams.record(h,'2026-11-08','C','A',3,1,'Liga',week=11)
        ref=teams.reference(fixture(),h)
        self.assertEqual(ref['tipo'],'comunes')
        self.assertGreater(ref['ventaja'],0)
        self.assertLess(ref['ventaja'],.5)
        teams.record(h,'2025-12-10','B','C',3,0,'Otra')
        ref=teams.reference(fixture(),h)
        self.assertEqual(ref['tipo'],'directo')
        self.assertEqual(ref['n'],1)
        self.assertLess(ref['ventaja'],0)
        self.assertEqual(ref['casos'][0]['sede'],-1)

    def test_strict_lineup_capture(self):
        kick='2026-12-12T20:00Z'
        fx=dict(kick=kick,id='2',teams=['6','4'])
        c=dict(id='2',date=kick,status={'type':dict(state='pre',name='STATUS_SCHEDULED')})
        line=lambda t:dict(team={'id':t},roster=[dict(athlete=dict(id=t*100+j,displayName='X'),starter=True) for j in range(11)])
        doc=dict(header={'competitions':[c]},rosters=[line(4),line(6)])
        now=pf.parse(kick)-timedelta(minutes=45)
        ok=pf.capture(doc,fx,now)
        self.assertIn('600',ok['starters'][0])
        self.assertIsNone(pf.capture(doc,fx,pf.parse(kick)))
        self.assertIsNone(pf.capture(doc,fx,now-timedelta(hours=3)))
        c['status']['type']['state']='in'
        self.assertIsNone(pf.capture(doc,fx,now))
        c['status']['type']['state']='pre'
        doc['rosters'][1]['roster'].pop()
        self.assertIsNone(pf.capture(doc,fx,now))

    def test_shape_and_starters(self):
        past={str(i):dict(name=str(i),position='G' if i==0 else 'CF',starter='1',minutes='80',sot='1',
                        goals='0',shots='2',fouls_committed='2',assists='0') for i in range(11)}
        x,a=teams.profile([past],None,'reconstruido')
        self.assertEqual(a['origen'],'probable')
        y,b=teams.profile([past],{str(i):str(i) for i in range(1,12)},'captura')
        self.assertEqual(b['repiten'],10)
        self.assertEqual(b['conHistorial'],10)
        self.assertFalse(np.array_equal(x,y))

    def test_no_same_round_or_target_results(self):
        rows=[]
        rng=np.random.default_rng(156)
        for i in range(104):
            g=dict(base(),fecha=str(date(2026,8,1)+timedelta(days=i)),jornada=min(102,i+1),liga='L',
                   real=[[1,11,4,6,9,1,0,0,1,3],[0,10,3,6,7,2,0,0,1,3]])
            rows.append((g,rng.normal(size=(2,30)),dict(referencia=dict(ventaja=.1,tipo='comunes'))))
        def predict():
            return list(hybrid.predictions(rows,'2026-11-01'))[102][1]
        before=predict()
        self.assertEqual(before['entrenamiento'],101)
        for i in [101,102,103]:rows[i][0]['real'][0][0]=6
        self.assertEqual(before,predict())

    def test_replay_and_components(self):
        mu=engine.combined(base())
        self.assertEqual(mu[0,0],1.45)
        self.assertEqual(mu[0,1],11.)
        self.assertAlmostEqual(mu[1,9],4-1.45)
        p=dict(key='h12',estimacion=mu)
        for n in (0,engine.N+1):
            with self.assertRaises(ValueError):engine.play(p,n)
        for n in (1,engine.BLOCK+1,engine.N):
            c=engine.play(p,n)
            self.assertEqual(c[0][9],c[1][2]-c[1][0])
            self.assertLessEqual(c[0][0],c[0][2])
        self.assertEqual(c,engine.play(p,engine.N))

    def test_private_hybrid_view(self):
        user={'id':8}
        with self.assertRaises(ValueError):lab.payload('/modelo/once/g1',user,9)
        if not lab.snapshot().exists():self.skipTest('Sin temporada local')
        d=lab.payload('/modelo/datos',user,8)
        if not d.get('revisionHibrido'):self.skipTest('Sin modelo combinado')
        g=next(g for g in d['games'] if not g['real'])
        h=lab.payload('/modelo/once/'+g['key'],user,8)['hibrido']
        self.assertEqual(h['medias'],g['estimacion'])
        self.assertEqual(h['cantidades'],lab.payload('/modelo/jugadores/'+g['key'],user,8)['indicators'])
        for p in (h,h['ensayo']):
            score=p['marcadores'][0]
            sample=lab.payload('/modelo/escena/'+p['key']+'/'+str(score['escenario']),user,8)['counts']
            self.assertEqual([x[0] for x in sample],[score['local'],score['visita']])
            self.assertAlmostEqual(sum(p['probabilidad']),1)
            self.assertEqual(len(p['marcadores']+p['alternativas']),5)
            self.assertEqual(p['size'],500000)
