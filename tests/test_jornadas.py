"""Pruebas del entrenamiento por jornada, sin llamadas al proveedor ni a Telegram."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
try:
    import jornadas as j
finally:
    sys.path.pop(0)

def game(day,week,home,away,goals=1):
    y=np.array([[goals,11,4,6,9,2,0,1,2,3],[1,10,4,5,12,3,0,1,1,4-goals]],dtype=float)
    return j.Match(f'2026-10-{day:02}',home,away,week,y,{},'prueba')

class JornadaTest(unittest.TestCase):
    def test_anterior_estricta(self):
        a=game(1,1,'A','B')
        pool=[a,game(5,1,'C','D'),game(6,1,'E','F'),game(2,2,'X','Y'),game(2,4,'G','H')]
        self.assertEqual(j.previous(pool,2,'2026-10-05'),[a])
    def test_fecha_y_resultado_reservados(self):
        games=[game(1,1,'A','B'),game(1,1,'C','D'),game(3,2,'A','D'),
               game(4,2,'B','C'),game(6,3,'A','C'),game(6,3,'D','B')]
        first=j.walk(games,[],3,{},n=2000)
        self.assertEqual([r['partidos'] for r in first],[2,2,4,4])
        self.assertEqual([r['errores_previos'] for r in first],[0,0,2,2])
        games[2].values[0,0]=4
        games[4].values[0,0]=0
        second=j.walk(games,[],3,{},n=2000)
        for k in j.META:
            self.assertEqual(first[0][k],second[0][k])
            self.assertEqual(first[1][k],second[1][k])
            self.assertNotEqual(first[2][k]['medias'],second[2][k]['medias'])
        games[4].values[0,0]=3
        third=j.walk(games,[],3,{},n=2000)
        for k in j.META:
            self.assertEqual(second[2][k],third[2][k])
            self.assertEqual(second[3][k],third[3][k])
    def test_xg_y_sensibilidad(self):
        g=game(1,1,'A','B')
        v={g.key:[('2026-10-02',[2.75,.2],'test')]}
        self.assertEqual(j.chance_targets([g],g.values,'2026-10-02',v)[1],0)
        self.assertEqual(j.chance_targets([g],g.values,'2026-10-03',v)[1],1)
        m=g.values.copy()
        m[0,0]=2.
        for contrast in (1.,1.45):
            a=j.adjust(m,contrast)
            self.assertAlmostEqual(a[:,0].sum(),3.)
            self.assertAlmostEqual(a[0,0]/a[1,0],2**contrast)
            np.testing.assert_allclose(a[:,9],a[::-1,2]-a[::-1,0])
