from .entrenar import *
from .fuentes import valid,game
from .enlace import match
from .medir import compare
from copy import deepcopy
import unittest

class Tests(unittest.TestCase):
    def rows(self):
        return [game(2023,'ENG',f'2023-08-{i:02}','ENG/a','ENG/b',dict(goles=[0,1],remates=[9,7],arco=[2,1]))
                for i in range(1,12)]

    def test_empty(self):
        self.assertEqual(valid(dict(remates=[0,0],posesion=[50,50],corners=[3,4])),{})

    def test_missing_goalkeeper(self):
        z=valid(dict(remates=[9,6],arco=[3,1],posesion=[60,40],corners=[2,1],paradas=[None,2]))
        self.assertNotIn('paradas',z)
        self.assertNotIn('fueras',z)

    def test_impossible_save(self):
        z=valid(dict(remates=[9,6],arco=[3,1],posesion=[60,40],corners=[2,1],paradas=[2,2]))
        self.assertNotIn('paradas',z)

    def test_ambiguous(self):
        rows=self.rows()
        self.assertEqual(match(rows,rows),{'ENG/a':'ENG/a','ENG/b':'ENG/b'})
        both=rows+[dict(g,h='ENG/c') for g in rows]
        self.assertNotIn('ENG/a',match(both,rows))
        self.assertNotIn('ENG/c',match(both,rows))

    def test_no_leak(self):
        a=self.rows()
        a.append(dict(a[8],kind='C',lg='ENG_FA'))
        a.sort(key=keys)
        b=deepcopy(a)
        for g in b:
            if g['day']>='2023-08-09':g['z']['remates']=[33,44]
        left,right=[cup_features(ds) for ds in (a,b)]
        self.assertEqual(len(left[0]),1)
        np.testing.assert_array_equal(left[1],right[1])
        self.assertFalse(np.array_equal(left[2][:,:,1],right[2][:,:,1]))

    def test_by_date(self):
        a=compare({'m':np.array([1,3,7])},{'m':np.zeros(3)},['a','a','b'])[0]
        self.assertEqual((a['inferior'],a['superior']),(2,7))

    def test_vertical(self):
        g=self.rows()
        target=deepcopy(g[-1])
        target['kind']='C'
        before=cup_features(g[:-1]+[target])[1][0]
        normal=mo.features(g)[0][-1]
        # Columnas propias del espacio de diez ligas fuera de esta muestra.
        np.testing.assert_allclose(before[:,:,14:],normal[:,:,5:],equal_nan=True)
        np.testing.assert_allclose(before[:,:,:4],normal[:,:,:4],equal_nan=True)

if __name__=='__main__':unittest.main()
