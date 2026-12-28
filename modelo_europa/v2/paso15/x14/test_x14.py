"""Control de límites temporales, identidades y métricas sin acceder a sellos reales."""
from .medir import Profiles, scores, paired, np, number, attach, CUR, LAST
import unittest

def game(day,w=1,y=2024,kind="L",x=100):
    return dict(day=f'{y}-09-{day:02d}',w=w,y=y,kind=kind,h='H',a='A',
                t={'pases':[x,2*x],'duelos':[x,2*x]})

class TestX14(unittest.TestCase):
    def test_fecha_jornada_y_corte(self):
        ok=[game(1),game(2)]
        future=[game(3,w=4,x=800),game(4,x=800),game(5,x=800),game(6,x=800)]
        target=game(5,w=4)
        def ctx(games):return Profiles(games).context(target,'2024-09-03')
        np.testing.assert_equal(ctx(ok),ctx(ok+future))
        np.testing.assert_equal(Profiles(ok).context(target),Profiles(ok+future[:1]+future[2:]).context(target))
        self.assertEqual(ctx(ok)[0,2],100)

    def test_pesos_y_orden(self):
        data=[game(1),game(2,kind='U',x=200),game(3,kind='C',x=400)]
        vec=Profiles(data).context(game(4,w=3))
        self.assertEqual(vec.shape,(2,52))
        self.assertAlmostEqual(vec[0,2],300/1.75)
        self.assertAlmostEqual(vec[0,3],600/1.75)
        np.testing.assert_equal(vec[0,26:],vec[1,:26])

    def test_soporte(self):
        data=[game(i,y=2023) for i in range(1,6)]
        for n in (4,5):
            z=Profiles(data[:n]+[game(1)]).context(game(3,w=2))
            self.assertTrue(np.isnan(z[0,2]))
            self.assertEqual(np.isfinite(z[0,2*len(CUR)]),n==5)
        self.assertIsNone(number(''))
        self.assertIsNone(number('nan'))
        self.assertEqual(number('0'),0)

    def test_identidad(self):
        k=('ESP','2024-01-01','a','b')
        g={'z':{'goles':[0,1]},'t':{}}
        for sus in [(*k[:2],'b','a'),k]:
            attach({k:g},*sus,[1,0],{'pases':[200,220]})
        self.assertFalse(g['t'])
        attach({k:g},*k,[0,1],{'pases':[200,220],'area':[None,10]})
        self.assertEqual(g['t'],{'pases':[200,220]})

    def test_redondeo(self):
        z=scores(np.array([[1.5,2.49]]),np.array([[2.,2.]]))
        self.assertEqual(z[0,1],1)

    def test_remuestreo_bloque(self):
        day=np.array([1,1,2,2])
        obs=np.ones((4,2))
        a=obs.copy()
        a[::2]+=1
        row=paired(day,a,obs,obs)[0]
        self.assertEqual((row['inf'],row['sup']),(.5,.5))

if __name__=='__main__':unittest.main()
