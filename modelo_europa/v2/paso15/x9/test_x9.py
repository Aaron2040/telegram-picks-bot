import unittest
from dataclasses import replace
from datetime import date
import json
import numpy as np

from .entrenar import verify, code, PATH
from .evaluar import datos, forecast, aggregate, score, discard, capas
from .modelo import predict


def neutral(a=0., d=0.):
    return dict(total=dict(coef=[0.,0.],dispersion=a),
                reparto=dict(coef=[0.,0.,0.],dispersion=d))


class Tests(unittest.TestCase):
    g = datos.Fixture('TEST','2026-10-09',7,'A','B')
    ref = datos.Ref((1.,1.6),(2.,1.),(),(),'2026-10-08')

    def test_limit(self):
        mat, p, gap = forecast(self.g,self.ref,neutral())
        np.testing.assert_allclose(mat,capas.poisson(self.ref.mu),atol=1e-15)
        expected = capas.calibrated(datos.sign_probs(capas.poisson(self.ref.uefa)))
        np.testing.assert_allclose(p,expected,atol=1e-14)
        self.assertLess(gap,1e-12)

    def test_dispersion(self):
        mat,_ = predict((1.9,1.2),neutral(.05,.1))
        inv,_ = predict((1.2,1.9),neutral(.05,.1))
        self.assertAlmostEqual(mat.sum(),1)
        np.testing.assert_allclose(mat,inv.T,atol=1e-14)

    def test_cutoff(self):
        for day in ('2026-10-09','2026-10-10',''):
            with self.assertRaises(ValueError):
                forecast(self.g,replace(self.ref,through=day),neutral())
        with self.assertRaises(ValueError):
            forecast(replace(self.g,week=1),self.ref,neutral())

    def test_no_test_season(self):
        for year in (2025,2026):
            with self.assertRaisesRegex(ValueError,'otra campaña'):
                verify([(date(year,10,9).toordinal(),)])

    def test_lock(self):
        p = json.loads(PATH.read_bytes())
        self.assertEqual(p['codigo'],code())
        mat,probs,_ = forecast(self.g,self.ref,p['modelo'])
        self.assertAlmostEqual(mat.sum(),1)
        self.assertAlmostEqual(probs.sum(),1)
        self.assertGreaterEqual(mat.min(),0)

    def test_paired_days(self):
        mat,p,_ = forecast(self.g,self.ref,neutral())
        s = score(mat,p,(1,1))[0]
        a,b = dict(s,top3=0),dict(s,top3=1)
        t = aggregate([(self.g,(1,1),a,b),(self.g,(1,1),b,a)])
        self.assertEqual(t['top3']['IC95'],[0.,0.])
        self.assertEqual(t['top3']['gana'],1)
        self.assertEqual(t['top3']['pierde'],1)
        self.assertTrue(discard(t))
        t['top3']['diferencia']=.01
        self.assertFalse(discard(t))
        t['logloss']['diferencia']=.0001
        self.assertTrue(discard(t))
