"""Controles sintéticos. No abren registros reales ni puntúan el historial."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

import numpy as np

from . import registrar as reg
from . import previas as p


class Control(TestCase):
    def setUp(self):
        self.now = datetime(2027,1,2,11,tzinfo=timezone.utc)
        self.start = self.now+timedelta(hours=1)
        self.key = ('L','2027-01-02',3,'A','B')
        self.t = reg.r.iso(self.now-timedelta(minutes=5))
        self.base = dict(id='k',partido=list(self.key),inicio=reg.r.iso(self.start),emitido=self.t,
                         V2_cal={'emitido':self.t})
        self.r1 = dict(self.base,emitido_v2=self.t)
        self.q = dict(self.base,base_observada=self.t,cal_observada=self.t,captura=self.t)
        self.schedule = {self.key:self.base['inicio']}

    def ok(self,now=None):
        return reg.valid(self.base,self.r1,self.q,self.schedule,now or self.now)

    def test_inicio_exclusivo(self):
        self.assertTrue(self.ok())
        self.assertFalse(self.ok(self.start))
        self.assertFalse(self.ok(self.start+timedelta(seconds=1)))

    def test_horas_y_cuotas(self):
        self.q['captura'] = reg.r.iso(self.start)
        self.assertFalse(self.ok())
        self.q = None
        self.assertFalse(self.ok())

    def test_cambio_hora(self):
        self.schedule[self.key] = self.t
        self.assertFalse(self.ok())

    def test_par(self):
        self.r1['id'] = 'otro'
        self.assertFalse(self.ok())
        self.r1 = None
        self.assertFalse(self.ok())

    def test_casas(self):
        for prices in [{'A':[2,3]},{'A':[2,3],'B':[0,3]},{'A':[2,3],'a':[2,3]}]:
            with self.assertRaises(ValueError):
                reg.median(prices,2)
        np.testing.assert_allclose(reg.median({'A':[2,3],'B':[3,2]},2),[.5,.5])

    def test_no_sobrescribir(self):
        with TemporaryDirectory() as td:
            path = Path(td)/'sello.json'
            reg.write_once(path,{'x':1})
            with self.assertRaises(FileExistsError):
                reg.write_once(path,{'x':2})
            self.assertEqual(json.loads(path.read_bytes()),{'x':1})
            later = Path(td)/'posterior.json'
            with self.assertRaises(ValueError):
                reg.write_once(later,{},self.start,lambda:self.start)
            self.assertFalse(later.exists())

    def test_repeticion(self):
        with TemporaryDirectory() as td, patch.object(reg,'PRIVATE',Path(td)), \
             patch.object(reg,'verify_seal',return_value={}),patch.object(reg,'audit',return_value={'k'}), \
             patch.object(reg,'pending',return_value=({'k':self.base},1)),patch.object(reg,'issue') as issue:
            reg.emit()
            issue.assert_not_called()

    def test_recuperacion_de_terna_sintetica(self):
        mu = [1.3,.8]
        raw = np.bincount(p.capas.MASK.ravel(),p.capas.poisson(mu).ravel(),minlength=3)
        np.testing.assert_allclose(p.intensidades(raw),mu,rtol=1e-9)
