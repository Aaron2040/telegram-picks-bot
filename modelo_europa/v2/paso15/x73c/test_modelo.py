import unittest
import numpy as np
from .modelo import combine, TARGETS
from .comparar import verify_source
from ..x73.especialistas import FIELDS


class TestC1(unittest.TestCase):
    def setUp(self):
        self.old=np.ones((3,2,len(FIELDS)))
        self.old[:,:,FIELDS.index('posesion')]=50.
        self.old[:,:,FIELDS.index('arco')]=[3.,5.]
        self.raw=np.full_like(self.old,2.)
        self.raw[:,:,FIELDS.index('posesion')]=[49.,51.]
        self.disp=np.full((3,len(FIELDS)),.1)

    def combine(self):
        return combine(self.old,self.raw,self.disp,FIELDS)

    def test_identity(self):
        before=self.old.copy()
        result=self.combine()
        np.testing.assert_equal(self.old,before)
        for i,name in enumerate(FIELDS):
            expect=self.raw if name in TARGETS else self.old
            np.testing.assert_equal(result.means[:,:,i],expect[:,:,i])
            self.assertTrue(np.all(result.specialist[:,i]==(name in TARGETS)))
            self.assertTrue(np.all(np.isfinite(result.dispersion[:,i])==
                                  (name in TARGETS and name!='posesion')))

    def test_fallback(self):
        j=FIELDS.index('fueras')
        self.raw[0,1,j]=np.nan
        self.disp[1,j]=np.nan
        self.disp[2,j]=0.
        result=self.combine()
        np.testing.assert_equal(result.specialist[:,j],[False,False,True])
        np.testing.assert_equal(result.means[:2,:,j],self.old[:2,:,j])
        self.assertEqual(result.dispersion[2,j],0.)

    def test_saves(self):
        j=FIELDS.index('paradas')
        self.raw[:,:,j]=[7.,4.]
        self.raw[:,:,FIELDS.index('arco')]=[1.,1.]
        result=self.combine()
        np.testing.assert_equal(result.means[0,:,j],[5.,3.])
        self.assertTrue(result.limited.all())

    def test_possession(self):
        self.raw[1,1,FIELDS.index('posesion')]=20
        with self.assertRaises(ValueError):
            self.combine()

    def test_source(self):
        verify_source()
