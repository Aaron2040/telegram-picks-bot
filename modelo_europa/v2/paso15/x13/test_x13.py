"""Controles sintéticos. No leen resultados de la prueba para reajustar."""
import unittest
from copy import deepcopy
from .datos import game, HERE, digest
from .evaluar import interval
from .ajuste import *
from .seleccion import measures

def sample():
    games=[]
    for year in (2023,2024):
        for i in range(1,13):
            for t,b in [('a','b'),('c','d')]:
                games.append(game(year,'ENG',f'{year}-08-{i:02}','ENG/'+t,'ENG/'+b,
                                  dict(goles=[i%3,1],arco=[i%4,2]),week=i))
    return games

class Controls(unittest.TestCase):
    def setUp(self):
        self.a=sample()
        self.b=deepcopy(self.a)
        for g in self.b:
            if g['day']>='2024-08-08':
                g['z'].update(goles=[0,8],arco=[1,16])

    def test_poisson(self):
        a,b=[poisson(ds,2024,180) for ds in (self.a,self.b)]
        np.testing.assert_array_equal(a[:16],b[:16])
        self.assertFalse(np.allclose(a[16:],b[16:]))

    def test_x8_inputs(self):
        a,b=[cb.arrays(list(pi_rows(ds)),'X8-B') for ds in (self.a,self.b)]
        np.testing.assert_array_equal(a[:-8],b[:-8])
        self.assertFalse(np.allclose(a[-8:],b[-8:],equal_nan=True))

    def test_x8_classifier(self):
        a,b=[cat(ds,2024)[0] for ds in (self.a,self.b)]
        np.testing.assert_array_equal(a[:16],b[:16])
        np.testing.assert_allclose(a.sum(1),1.)

    def test_specialists(self):
        a,b=[features(ds) for ds in (self.a,self.b)]
        np.testing.assert_array_equal(a[0][:-8],b[0][:-8])
        self.assertTrue(np.isnan(a[2][:,:,3]).all())
        x,y=[stat(ds,2024,config(),2)[0] for ds in (a,b)]
        np.testing.assert_array_equal(x[:16],y[:16])

    def test_second_delay(self):
        g=game(2023,'ENG2','2023-08-10','ENG/up','ext/ENG/z',dict(goles=[2,1]),'D')
        self.assertEqual(available(g),'2024-07-01')
        cfg=dict(config(),second=True)
        self.assertNotIn(g,select(self.a+[g],2024,cfg))
        self.a[-1]['h']='ENG/up'
        self.assertIn(g,select(self.a+[g],2024,cfg))
        self.assertNotIn(g,select(self.a+[g],2023,cfg))
        self.assertNotIn(g,select(self.a+[g],2024,config()))

    def test_window(self):
        old=game(2021,'ENG','2021-08-01','ENG/a','ENG/b',dict(goles=[2,1]))
        for spec,wanted in [(config(),False),(config('B',short=True),False),(config('B'),True)]:
            self.assertEqual(old in select(self.a+[old],2024,spec),wanted)
        self.assertTrue(all(g['y']<=2023 for g in select(self.a,2023,config())))

    def test_goals(self):
        p,top=distribution(np.array([[3.,.4],[.4,3.]]))
        np.testing.assert_allclose(p.sum(1),1.)
        self.assertEqual(p.argmax(1).tolist(),[0,2])
        self.assertEqual(len(set(map(tuple,top[0]))),3)
        y=arrays(self.a[:2])
        np.testing.assert_allclose(measures('poisson_1X2',y,None,p=np.eye(3)[[1,1]])['rps'],0.)

    def test_dates(self):
        days=np.repeat(['a','b'],[3,2])
        lo,hi=interval(days,np.array([[2],[3],[4],[1],[0]]))
        self.assertEqual((lo.item(),hi.item()),(.5,3.))

    def test_freeze(self):
        for path in HERE.glob('cierre_*.json'):
            data=read(path)
            for name,sha in {**data['ficheros'],'PROTOCOLO.md':data['protocolo'],'eleccion.json':data['eleccion']}.items():
                self.assertEqual(digest(HERE/name),sha)

if __name__=='__main__':unittest.main()
