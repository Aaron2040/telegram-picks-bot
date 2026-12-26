from . import motor as x
import unittest
import numpy as np

class TestHistorial(unittest.TestCase):
    def test_2627_exclusiva(self):
        with self.assertRaises(ValueError):x.factors({}, {}, [('2026-05-11','ENG',30,'a','b')])
        with self.assertRaises(ValueError):x.extend({'ENG':[]},{'ENG':[(2,0,(),None,'','2026-09-03')]},True)

    def test_fechas(self):
        league,targets=x.m.read(2026)
        prior=x.history()
        key=next(iter(targets))
        a=x.factors(league,prior,[key])
        for row in league[key[1]]:
            if row[0]>=x.m.day(key[0]) or row[1]>=key[2]:
                row[3][:]=91
        b=x.factors(league,prior,[key])
        for name in ['V2','H']:
            for v,w in zip(a[key][name],b[key][name]):
                np.testing.assert_equal(v,w)

    def test_identidad_sin_nuevas_filas(self):
        league,targets=x.m.read(2026)
        rows=x.factors(league,{lg:[] for lg in league},list(targets)[:5])
        for g in rows.values():
            for ratio,_ in g.values():np.testing.assert_allclose(ratio,1)
        fn=x.scenario()
        for h in (True,False):
            grid=fn['distribution'](np.array([[1.25,1.11]]),h)
            self.assertAlmostEqual((grid@fn['SIGN']).sum(),1)
