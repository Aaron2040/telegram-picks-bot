import unittest
from . import motor as m
from . import comparar as c
import numpy as np

class X6Test(unittest.TestCase):
    def test_window(self):
        with self.assertRaises(ValueError):m.read(2025)
        past,obs=m.read(2024)
        key=next(iter(obs))
        a=m.forecast(past,[key],2024,m.GRID)
        for row in past[key[1]]:
            if row[0]>=m.day(key[0]):row[3][:]=83
        b=m.forecast(past,[key],2024,m.GRID)
        for cfg in m.GRID:
            self.assertLess(a[cfg][key]['hasta'],key[0])
            for model in ('H','V2'):
                self.assertAlmostEqual(a[cfg][key][model][0].sum(),1)
                for x,y in zip(a[cfg][key][model],b[cfg][key][model]):
                    np.testing.assert_equal(x,y)

    def test_block(self):
        w,i=c.blocks(['a','a','b'])
        self.assertEqual(i[0],i[1])
        self.assertTrue((w.sum(1)==2).all())

    def test_x61_cerrado(self):
        from unittest.mock import patch
        with patch.object(m,'read',side_effect=AssertionError('No leer partidos al estar cerrado')):
            self.assertEqual(c.seal(),0)
