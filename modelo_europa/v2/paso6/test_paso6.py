"""Pruebas sobre el corte de diciembre y el servicio privado. No inicia tareas de actualización."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
from plantilla_previa import availability, player_blocks, LEAGUES, SNAP
from tools import admin_lab, lab_v2


class TestPaso6(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.batch = json.loads((HERE/'resultados/panel.json').read_bytes())
        cls.rows = cls.batch['juegos']
        cls.model = json.loads((HERE/'resultados/modelo_v2.json').read_bytes())

    def test_previo(self):
        self.assertEqual(len(self.rows), 1440)
        self.assertLess(self.model['goles']['ultima_fecha'], self.model['goles']['corte_exclusivo'])
        for row in self.rows.values():
            self.assertLessEqual(row['corte'], row['fecha'])
            self.assertGreaterEqual(row['jornada'], 2)
            self.assertAlmostEqual(sum(row['probabilidad']), 1, places=5)
            self.assertEqual(len(row['marcadores']), 5)
            for team in row['equipos']:
                if team['ultima']:
                    self.assertLess(team['ultima'],row['fecha'])
                if team['parte']:
                    delta=(date.fromisoformat(row['fecha'])-date.fromisoformat(team['parte'])).days
                    self.assertTrue(0<delta<=10)
                    self.assertIsNotNone(team['bajas'])
                else:
                    self.assertIsNone(team['bajas'])
                self.assertIn(len(team['titulares']), (0,11))

    def test_ausencias(self):
        m=SimpleNamespace(day='2026-10-12',league='Premier League',panel={'local':'X','visita':'Y'})
        code=LEAGUES[m.league][:3]
        reports={code:{'2026-10-01':{'clubs':{'X':4}},'2026-10-12':{'clubs':{'X':3}}}}
        self.assertEqual(availability(m,0,reports),(None,None))
        reports[code]['2026-10-10']={'clubs':{'X':0}}
        self.assertEqual(availability(m,0,reports),('2026-10-10',0))
        self.assertEqual(availability(m,1,reports),(None,None))

    def test_no_leer_acta_del_partido_ni_adelantos(self):
        def match(day,week):
            return SimpleNamespace(day=day,week=week,league='Premier League',clubs=['X','Y'],
                                   panel={'local':'X','visita':'Y'},score=(1,0))
        ms=[match('2026-09-01',1),match('2026-09-02',3),match('2026-09-03',2)]
        starter=dict(position='G',minutes='0',starter='1',name='test')
        eleven={str(i):dict(starter,position=p,name=str(i)) for i,p in enumerate(['G']+['LB']*4+['M']*4+['F']*2)}
        # El cambio de once se produce en una jornada adelantada y en la evaluada.
        other={k:dict(v,name='otra plantilla') for k,v in eleven.items()}
        groups={0:[eleven]*2,1:[other]*2,2:[other]*2}
        xi,_,trace=player_blocks(ms,groups,{})
        self.assertEqual(trace[2][0]['partidos'],1)
        self.assertNotIn('otra plantilla',trace[2][0]['titulares'])
        groups.pop(2)
        new,_,again=player_blocks(ms,groups,{})
        np.testing.assert_equal(xi[2],new[2])
        self.assertEqual(trace[2],again[2])

    def test_recuento(self):
        all_games=self.batch['comparacion']['Desde J2']
        self.assertEqual(all_games['modelos']['V2'],[125,350,711])
        self.assertEqual(all_games['modelos'][all_games['ref']],[130,353,697])
        for part in self.batch['comparacion'].values():
            for stats in part['estadisticas'].values():
                self.assertEqual(len(stats),10)
                for row in stats.values():
                    self.assertAlmostEqual(row['acierto'],row['exactos']/(2*part['n']))
                    self.assertAlmostEqual(row['acierto_total'],row['total_exacto']/part['n'])

    def test_privacidad(self):
        for path in ('datos','jugadores/v123','escena/v123/1'):
            for user in ({'id':31},{'id':30,'is_bot':True},{}):
                with self.assertRaises(ValueError):
                    admin_lab.payload('/modelo/'+path,user,30)
        self.assertNotIn('/modelo/panel.json',admin_lab.ASSETS)

    def test_uniones_y_escenas(self):
        with patch.object(admin_lab,'auto_update',False),patch.object(admin_lab,'snapshot',return_value=SNAP):
            data=admin_lab.payload('/modelo/datos',{'id':30},30)
            self.assertEqual(data['v2Info']['partidos'],1440)
            self.assertTrue(all(g.get('v2') and g.get('hibrido') for g in data['games']))
            v=data['games'][0]['v2']
            for score in v['marcadores']:
                scene=admin_lab.payload('/modelo/escena/'+v['key']+'/'+str(score['escenario']),{'id':30},30)
                self.assertEqual([x[0] for x in scene['counts']],[score['local'],score['visita']])
                for team in scene['counts']:
                    self.assertGreaterEqual(team[1],team[2]+team[8])
                    self.assertGreaterEqual(team[2],team[0])

    def test_descartar_fixture_equivocado(self):
        key=next(iter(self.rows))
        value=dict(self.rows[key],local='Otro club')
        data={'season':self.batch['temporada']}
        lab_v2.attach(data,{key:value},{},lab_v2.stamp())
        self.assertNotIn('v2Info',data)
        self.assertNotIn('v2',value)

if __name__=='__main__': unittest.main()
