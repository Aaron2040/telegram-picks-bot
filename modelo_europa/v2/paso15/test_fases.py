import unittest, tempfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
from . import registro as r

class Register(unittest.TestCase):
    def test_clean(self):
        stamp=datetime(2026,12,24,10,tzinfo=timezone.utc)
        g=dict(liga='liga',local='A',visita='B',jornada=3,fecha='2026-12-25',real=None)
        v=dict(estimacion=[[1],[2]],marcadores=[],hasta='2026-12-23',probabilidad=[.5,.3,.2],corte='2026-12-24')
        g['movil']=v
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'t.jsonl'
            def save(t,match=g):
                return r.freeze([match],{r.ident(g):v},{r.ident(g):'2026-12-25T19:00:00Z'},p,lambda:t)
            self.assertEqual(save(stamp+timedelta(days=2)),0)
            self.assertEqual(save(stamp+timedelta(days=1)),0)
            self.assertEqual(save(stamp,g|{'real':[[1],[2]]}),0)
            self.assertEqual(save(stamp),1)
            old=p.read_bytes()
            self.assertEqual(save(stamp),0)
            self.assertEqual(old,p.read_bytes())
            for n in (1,0):
                self.assertEqual(r.extend('test',lambda row:{'p':1},p,lambda:stamp),n)
            self.assertTrue(p.read_bytes().startswith(old))
            self.assertEqual(len(r.wide(r.records(p))),1)

from . import cuotas as q
class Prices(unittest.TestCase):
    def test_prices(self):
        self.assertAlmostEqual(sum(q.normalize([2,3,4])),1)
        for bad in ([0,2,3],[2,3,1],[float('nan'),2,3],[2,2]):
            with self.assertRaises(ValueError):q.normalize(bad)
        self.assertAlmostEqual(q.ev([.6,.2,.2],[2,3,4])[0],.2)
    def test_paper(self):
        g=dict(liga='x',fecha='2026-12-27',local='A',visita='B',jornada=2,real=[[2],[1]])
        t=r.parse('2026-12-24T18:00Z')
        base=dict(tipo='base',id=r.gid(g),inicio='2026-12-27T20:00Z',emitido=r.iso(t),V2=dict(probabilidad=[.6,.2,.2]))
        data=dict(book='Casa',odds=[2.,3.,4.],at=r.iso(t))
        cap=q.capture(base,data,t)
        with self.assertRaises(ValueError):q.capture(base,data,r.parse('2026-12-27T20:00Z'))
        with self.assertRaises(ValueError):q.capture(base,data|{'at':'2026-12-25T12:00Z'},t)
        self.assertEqual(q.evaluate([base,cap],[])['V2']['n'],0)
        from . import politica as pol
        base['V2_cal']=dict(base['V2'],emitido=r.iso(t))
        cap['casa']='bet365'
        res=q.evaluate([base,cap,cap|{'cuotas':[4,5,6],'emitido':'2026-12-25T00:00Z'}],[g],dict(pol.POLICY,utc=r.iso(t)))['V2_cal']
        self.assertAlmostEqual(res['logloss'],-__import__('math').log(.6))
        self.assertAlmostEqual(res['rps'],.1)
        self.assertEqual((res['n'],res['apuestas'],res['neto']),(1,1,1))

from . import capas as c
import numpy as np
class Calibration(unittest.TestCase):
    def test_t(self):
        for p in [[.4,.3,.3],[0,.2,.8],[1/3]*3]:
            calibrated=c.calibrated(p)
            self.assertEqual(np.argmax(calibrated),np.argmax(p))
            self.assertAlmostEqual(sum(calibrated),1)
            self.assertEqual(c.signs(dict(probabilidad=p),{'calibrar':False}),p)

class Confidence(unittest.TestCase):
    def test_history(self):
        for x,t in [(.60,'Alta'),(.5999,'Media'),(.5,'Media'),(.4999,'Baja')]:
            self.assertEqual(c.level([x,.26,.74-x]),t)
        rows=[dict(liga='A',fecha='2026-12-2'+str(d),local='a',visita='b',jornada=i,probabilidad=[.6,.3,.1]) for i,d in enumerate([1,1,2,3])]
        info=c.confidence(list(zip(rows,[(2,1),(0,0),None,(1,0)])),rows)
        self.assertEqual([info[r.ident(t)]['n'] for t in rows],[0,0,2,2])
        self.assertEqual(info[r.ident(rows[3])]['aciertos'],1)

class Goals(unittest.TestCase):
    def test_before(self):
        rows=[dict(liga=l,local='a',visita='b',fecha=d,jornada=i,estimacion=[[1],[1]]) for i,(l,d) in enumerate([('A','1'),('A','1'),('B','2'),('A','2'),('A','3')])]
        result=c.factors(list(zip(rows,[(0,0),(0,0),(0,0),(100,0),(0,0)])),rows)
        np.testing.assert_allclose([result[r.ident(g)] for g in rows],[1,1,1,150/154,1.12])
        self.assertAlmostEqual(c.poisson([1.,1.3]).sum(),1)

class Matrix(unittest.TestCase):
    def test_mass(self):
        p=[.20,.29,.51]
        m=c.align(c.poisson([1,1.4]),p)
        self.assertAlmostEqual(m.sum(),1)
        np.testing.assert_allclose(np.bincount(c.MASK.ravel(),m.ravel()),p,atol=1e-13)
        x=c.draw(m,122,100000)
        np.testing.assert_array_equal(x[:512],c.draw(m,122,512))
        np.testing.assert_allclose(np.bincount(1+np.sign(x[:,1]-x[:,0]))/len(x),p,atol=.006)

from unittest.mock import patch
from tools import lab_v2,admin_lab
from . import proceso
class Integration(unittest.TestCase):
    def test_flags(self):
        cfg=r.flags()
        row=dict(local='A',visita='B',liga='lg',fecha='2026-12-29',jornada=8,hasta='2026-12-22',corte='2026-12-23',
                 equipos=[],estimacion=[[1.2],[.8]],generado_con='2026-12-22',probabilidad=[.7,.2,.1],marcadores=[dict(local=1,visita=1)])
        bundle=dict(metodo={'version':'v2_combinada'},juegos={'g1':row},temporada='2026/27',hasta='2026-12-22',comparacion={})
        for k in cfg:
            with self.subTest(k=k),patch.object(r,'flags',return_value=cfg|{k:False}),patch.object(lab_v2,'load',return_value=bundle):
                item=dict(row,key='g1',real=None)
                lab_v2.attach(dict(season='2026/27',size=10000),{'g1':item},{'g1':[],'cards:g1':[]},1)
                x=item['v2']
                if k=='registro':
                    self.assertEqual(r.run(),0)
                    self.assertEqual(c.save_cal(),0)
                if k=='cuotas':
                    with self.assertRaises(ValueError):q.serve({},[])
                if k=='calibrar':self.assertEqual(x['probabilidad'],row['probabilidad'])
                if k=='confianza':self.assertNotIn('confianza',x)
                if k=='goles':self.assertEqual(x['estimacion'],row['estimacion'])
                if k=='simulacion':self.assertFalse(x['simulacionAlineada'])
                if k=='top3':self.assertEqual(x['marcadores'][0]['visita'],1)

    def test_reject_non_admin(self):
        for who in [dict(id=1),dict(id=2,is_bot=True)]:
            with self.assertRaises(ValueError):admin_lab.payload('/modelo/cuotas/g1',who,2,quote={'test':1})

    def test_sample(self):
        row=dict(estimacion=[[1.1,10,4,3,12,2,.02,2,1,3],[1.2,11,5,4,9,2.4,.1,2,1,2]],
                 probabilidad=[.45,.3,.25],simulacionAlineada=True)
        old=lab_v2.simulate(row|dict(simulacionAlineada=False),47,10000)
        sim=lab_v2.simulate(row,47,10000)
        np.testing.assert_array_equal(sim[:,:,5:7],old[:,:,5:7])
        np.testing.assert_array_equal(sim[:512,:,0],lab_v2.goal_sample(row,47,512))
        self.assertTrue(np.all(sim[:,:,2]>=sim[:,:,0]))

    def test_utc(self):
        self.assertEqual(r.iso(r.parse('2026-12-25T19:00:00+01:00')),'2026-12-25T18:00:00.000000Z')
        with self.assertRaises(ValueError):r.parse('2026-12-25T19:00')
        self.assertFalse(r.before(r.parse('2026-12-25T00:00Z'),'2026-12-25T22:00Z'))
