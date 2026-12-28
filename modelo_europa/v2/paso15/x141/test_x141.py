import unittest
from .modelo import Extended, np
from .indicadores import base_fields,form,waves
from .sb import visible
def game(d,w=1,y=2024,x=4,kind='L'):
    return dict(h='a',a='b',kind=kind,day=f'{y}-08-{d:02d}',w=w,y=y,add={'defensas':[x,3]})

class TestX141(unittest.TestCase):
    def test_snapshot(self):
        obs=[dict(teammate=False,keeper=False,location=[100-i,i]) for i in range(10)]
        self.assertIsNone(visible(obs[:-1]))
        self.assertEqual(visible(obs),(21,9,9))
        self.assertEqual(visible(obs+[dict(keeper=True,teammate=False,location=[120,10])]),(21,9,9))

    def test_form(self):
        self.assertFalse(form('4-4-2','4-2-4-1'))
        self.assertFalse(form('4-4-2',None))
        self.assertEqual(form('4-4-2','3-4-2-1'),{'defensas':[4,3],'punta':[2,1],'lineas':[3,4]})

    def test_oleadas(self):
        e=[[(1,44,0),(1,45,1),(2,46,0)]]*2
        self.assertEqual(waves(e,dict(remates=[2,2],corners=[1,1])),{'oleadas':[1/3,1/3]})
        self.assertEqual(waves(e,dict(remates=[2,3],corners=[1,1])),{})

    def test_valores(self):
        context=dict(z={'faltas':[10,14]},t={'entradas':[15,16],'pases':[300,500]})
        self.assertEqual(base_fields(context),{'intensidad':[5,10]})

    def test_fecha_corte_jornada(self):
        ok=[game(1),game(2)]
        target=game(6,5)
        base=Extended(ok).context(target)
        self.assertEqual(base.shape,(2,44))
        bad=[game(6,x=5),game(7,x=5),game(3,w=5,x=5)]
        np.testing.assert_equal(base,Extended(ok+bad).context(target))
        np.testing.assert_equal(base,Extended(ok+[game(4,x=5)]).context(target,'2024-08-03'))

    def test_minimos_y_pesos(self):
        old=[game(i,y=2023) for i in range(1,6)]
        a=Extended(old[:4]+[game(1)]).context(game(5,4))
        self.assertTrue(np.isnan(a).all())
        b=Extended(old+[game(1),game(2,x=3,kind='C')]).context(game(5,4))
        self.assertAlmostEqual(b[0,0],3.8)
        self.assertEqual(b[0,16],4)
        np.testing.assert_equal(b[0,22:],b[1,:22])
if __name__=='__main__':unittest.main()
