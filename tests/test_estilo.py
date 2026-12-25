"""Comprobar cortes, alineaciones y escenarios sin acceder a Telegram."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import unittest
import numpy as np
from tools import admin_lab

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
try:
    import estilo as e
finally:
    sys.path.pop(0)

class TestEstilo(unittest.TestCase):
    def test_escenarios(self):
        mu=np.array([[1.65,12,5,4,12,2,.1,2,3,4],[1,13,5,6,13,3,.13,2,3,3.35]])
        mix=[dict(tasas=mu.tolist(),peso=.6),dict(tasas=mu[::-1].tolist(),peso=.4)]
        sim=e.simulate_style(mix,172,3000)
        np.testing.assert_array_equal(sim[:,:,:1],e.simulate_style(mix,172,3000,goals_only=True))
        np.testing.assert_array_equal(sim[:,:,9],sim[:,::-1,2]-sim[:,::-1,0])
        self.assertTrue(np.all(sim[:,:,8]<=sim[:,:,1]-sim[:,:,2]))
        self.assertEqual(len(e.a.top_scores(sim,8)),8)
        self.assertEqual(len(e.a.top_scores(sim)),3)
        for s in e.a.top_scores(sim,8):
            self.assertEqual(sim[s['escenario']-1,:,0].tolist(),[s['local'],s['visita']])

    def test_puestos_y_suplentes(self):
        def xi(wing):
            return {str(n):dict(name=str(n),starter=str(int(n!=wing)),position='G' if n==0 else 'F',
                      minutes=90 if n!=wing else 18,shots=4 if n==11 else 1,sot=1,goals=0,fouls_committed=1)
                    for n in range(12)}
        past=[xi(11),xi(10),xi(11)]
        typical,other,_,line=e.player_input(past,5)
        self.assertEqual(len(set(line['usual'])),11)
        self.assertTrue(line['cambios'])
        self.assertNotIn('0',sum(line['cambios'],[]))
        self.assertFalse(np.array_equal(typical,other))
        self.assertGreater(line['rotacion'],0)

    def test_aislamiento_prepartido(self):
        # Un resultado o una alineación cambiados solo deben afectar partidos posteriores.
        folder=next(iter(e.a.FOLDERS))
        if not (e.a.CACHE/(folder+'_players.csv')).exists():self.skipTest('Sin muestra local')
        hist,_,last,vs=e.j.inputs(folder)
        if last<3:self.skipTest('Faltan jornadas')
        fixture=next(m for m in hist if m.week==3)
        games=[m for m in hist if m.week<=3]
        lineups=e.players(folder)
        def run():
            g=dict(liga=e.a.FOLDERS[folder],fecha=fixture.day,local=fixture.home,visita=fixture.away)
            with patch.object(e.a,'FOLDERS',{folder:g['liga']}),patch.object(e,'players',return_value=lineups),patch.object(e.j,'inputs',return_value=(games,[],3,vs)):
                e.enrich(dict(games=[g]),n=1000)
            return g['estilo']
        first=run()
        fixture.values[0,:4]=[6,26,16,12]
        for p in lineups[fixture.key,'H'].values():p.update(starter='0',goals='10',shots='20')
        second=run()
        self.assertEqual(first,second)
        self.assertLess(first['hasta'],fixture.day)

    def test_panel(self):
        path=admin_lab.snapshot()
        if not path.exists():self.skipTest('Sin paquete de temporada')
        games=admin_lab.archive(path,path.stat().st_mtime_ns)[0]['games']
        all_keys=set()
        for g in games:
            for model in (g,g['base'],g.get('estilo')):
                if not model:continue
                self.assertNotIn(model['key'],all_keys)
                all_keys.add(model['key'])
                both=model['marcadores']+model['alternativas']
                self.assertEqual(len(both),8)
                self.assertEqual(len({(s['local'],s['visita']) for s in both}),8)
                self.assertEqual(both,sorted(both,key=lambda s:-s['veces']))
                if model.get('mezcla'):
                    self.assertLess(model['hasta'],g['fecha'])
                    self.assertTrue(np.isclose(sum(p['peso'] for p in model['mezcla']),1))
                    self.assertEqual(np.shape(model['frecuentes']),(2,10))
                    self.assertIsInstance(admin_lab.payload('/modelo/jugadores/'+model['key'],{'id':71},71)['players'],list)
                    for s in both:
                        endpoint='/modelo/escena/'+model['key']+'/'+str(s['escenario'])
                        sample=admin_lab.payload(endpoint,{'id':71},71)
                        self.assertEqual(len(sample['rotation']),2)
                        self.assertEqual([v[0] for v in sample['counts']],[s['local'],s['visita']])
                        with self.assertRaises(ValueError):
                            admin_lab.payload(endpoint,{'id':72},71)
