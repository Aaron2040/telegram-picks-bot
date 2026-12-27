"""Controles de separación temporal, consistencia y conservación de V2."""
import unittest
import json
import csv
import numpy as np
from . import especialistas as s, comparar as c, progresivo as p


class TestEspecialistas(unittest.TestCase):
    def test_historia(self):
        keys=[('2026-08-'+day,'L',week,'A','B') for day,week in
              [('01',1),('02',4),('03',2),('03',3),('08',5)]]
        years=np.full(len(keys),2026)
        y=np.ones((len(keys),2,12))
        X,cut=s.features(keys,years,y)
        y[1:]=99
        Z,_=s.features(keys,years,y)
        np.testing.assert_equal(X[:4],Z[:4])
        self.assertFalse(np.allclose(X[4],Z[4],equal_nan=True))
        self.assertEqual(cut[3],('2026-08-01',1))

    def test_filtro_doble(self):
        ids=p.eligible(7,5,np.array([3,6,7,8,1,2]),np.array([3,5,1,1,1,6]),
                       np.array([1,1,1,1,0,1],bool))
        np.testing.assert_equal(ids,[0])

    def test_nb_normalizada(self):
        x=np.arange(3000)
        for a in (0.,.03,.1,1.6):
            prob=np.exp(-s.nll(x,7.,a))
            self.assertAlmostEqual(prob.sum(),1.,places=9)
            self.assertAlmostEqual((prob*x).sum(),7.,places=7)
        self.assertEqual(s.dispersion(np.full(100,4),np.full(100,4.)),0.)
        self.assertGreater(s.dispersion(np.tile([0,8],100),np.full(200,4.)),0.)

    def test_convolucion(self):
        base=np.ones((1,2,12))
        base[:,:,1]=15
        base[:,:,2]=5
        prob=np.bincount(c.capas.MASK.ravel(),c.capas.poisson([1,1]).ravel())
        y=np.full((1,2,12),3.)
        loss=c.v2_losses(base,np.array([prob]),y)
        np.testing.assert_allclose(loss[0,0,[1,2,8,9]],s.nll(3,[15.,5.,1.,4.]),atol=1e-10)

    def test_cortes(self):
        with (s.HERE/'cortes.csv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(set(x['objetivo'] for x in rows),{s.FIELDS[j] for j in s.ROLL})
        for row in rows:
            self.assertLess(row['ultima_fecha'],row['fecha'])
            self.assertLess(int(row['ultima_jornada']),int(row['jornada']))
            self.assertGreaterEqual(int(row['entrenados']),30 if row['objetivo']=='bandas' else 100)

    def test_sin_especialista(self):
        base=np.full((2,2,12),1.)
        base[:,:,10]=50.
        pred,active=c.apply(base,np.full_like(base,np.nan))
        np.testing.assert_equal(base,pred)
        self.assertFalse(active.any())
        np.testing.assert_equal(c.bootstrap(np.arange(3),np.arange(3),np.array([1,1,2])),[0.,0.])

    def test_huellas(self):
        for f in ['ajuste.json','emisiones.json','huellas.json']:
            if not (s.HERE/f).exists() and f=='huellas.json':
                continue
            for k,sha in json.loads((s.HERE/f).read_bytes())['huellas'].items():
                self.assertEqual(s.digest(s.HERE/k),sha)
