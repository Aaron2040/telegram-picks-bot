"""Pruebas de las variables prepartido y de las estadísticas con cobertura parcial."""
import unittest,sys
from pathlib import Path
import numpy as np
from tools import admin_lab as lab

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
try:
    import calibracion_estilo as c
    import bandas
finally:
    sys.path.pop(0)

class RachasTest(unittest.TestCase):
    def test_streak_cut(self):
        def match(week,day,goals):
            return dict(fecha=day,local='L',visita='V',liga='T',jornada=week,
              real=[[goals,12,4]+[0]*7,[2,13,5]+[0]*7],contexto=[{},{}])
        history=[match(j,str(j),int(j<=3)) for j in range(1,6)]
        target=match(6,'6',9)
        old=c.streaks(target,history)
        self.assertEqual(old[1][0]['derrotas'],5)
        self.assertEqual(old[1][0]['sin_marcar'],2)
        self.assertEqual(old[1][1]['victorias'],5)
        changed=c.streaks(target,history+[target,match(6,'5',6),match(4,'7',7)])
        np.testing.assert_array_equal(old[0],changed[0])

    def test_controls(self):
        path=lab.snapshot()
        if not path.exists():self.skipTest('Sin datos de temporada')
        data,games,_=lab.archive(path,path.stat().st_mtime_ns)
        if not data.get('evaluacion_rachas'):self.skipTest('Sin perfiles experimentales')
        entries=[games[g['key']] for g in data['games']+data['calendario']]
        n=0
        for g in entries:
            if g.get('sinPrevia'):continue
            self.assertEqual(len(g['forma']['rachas']),2)
            for m in g['forma']['comparacion']:
                self.assertAlmostEqual(sum(m['signo']),1,places=5)
                self.assertEqual(len(m['pesos']),3)
                self.assertEqual(m['pesos'],sorted(m['pesos'],reverse=True))
                self.assertLessEqual(sum(m['pesos']),1)
            b=g['bandas']
            if b['real'] is not None:
                self.assertIsNotNone(g['real'])
                self.assertGreater(sum(b['real']),0)
                n+=1
            if b['previsto'] is not None:self.assertGreaterEqual(b['muestra'],24)
        self.assertEqual(n,data['cobertura_bandas']['partidos'])

    def test_thin_history(self):
        self.assertIsNone(bandas.train({'liga':'Z'},[]))
        w=c.mix_weights([])
        self.assertAlmostEqual(w.sum(),1)
        self.assertTrue((w>=0).all())
