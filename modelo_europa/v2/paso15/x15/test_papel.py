"""Pruebas sintéticas de fase 2, sin abrir partidos de evaluación."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from fractions import Fraction as Q
from unittest.mock import patch
import json
import numpy as np
from .previas import (preview, fair, pick, decide, basket, index, v2prob, SEASONS, VARIANTS)
from .metricas import (metrics, select, passes, paths, draws, trajectory, limits, calibration)
from . import evaluar as e

K=('2024-09-10','19:00','E0','A','B')
ROW=dict(AvgH=2,AvgD=3,AvgA=4,B365H=2.5,B365D=3,B365A=4,MaxH=3,MaxD=4,MaxA=5,
         AvgCH=2,AvgCD=4,AvgCA=4,FTHG='2',FTAG='0',FTR='H',BFH=3,BFD=3,BFA=4)
CFG=('R1','1X2',5,'avg_prop','propio')

class TestFase2(unittest.TestCase):
    def test_decisiones_inmutables(self):
        def run(row):
            with TemporaryDirectory() as tmp:
                data={'1X2':{K:preview(row,SEASONS[0],'1X2')}}
                cfg=[('R1','1X2',u,m,'propio') for m in VARIANTS for u in (2,5,8)]
                return e.commit_decisions(Path(tmp),cfg,data)
        self.assertEqual(run(ROW),run(dict(ROW,FTR='A',FTHG='0',FTAG='4',AvgCH='',AvgCD=10,
                                             AvgCA=.1,B365CH=100,BFCA=None)))

    def test_sin_cierre(self):
        key2=('2024-09-11',*K[1:])
        pairs=[(k,0,'3','apuesta') for k in [K,key2]]
        res,_=e.liquidate(pairs,{K:e.scores(ROW),key2:e.scores(dict(ROW,FTHG='0',FTR='D'))},'1X2')
        def run(q):
            table=e.closing_table({K:q,key2:q},SEASONS[0])
            items,_=e.add_clv(res,table,'1X2','avg_prop')
            return metrics([K[0],key2[0]],items,100)
        a,b=run(ROW),run({})
        for k in ('saldo_u','roi_pct','aciertos','cuota','racha_perdidas','caida_u','liquidadas'):
            self.assertEqual(a[k],b[k])
        self.assertEqual((a['clv_pct'],b['sin_clv'],b['clv_pct'],b['roi_pct']),(50.,2,None,50.))

    def test_cesta(self):
        own,codes=basket(dict(ROW,PSH=100,PSD=200,PSA=300),SEASONS[0],'1X2',False)
        self.assertEqual(codes,('B365','BF'))
        self.assertEqual(own[0],Q(11,4))
        self.assertEqual(own,basket(dict(ROW,BFCH=3,BFCA=4),SEASONS[0],'1X2',False)[0])
        self.assertIsNone(basket(dict(ROW,BFH=None),SEASONS[0],'1X2',False)[0])

    def test_metodos(self):
        for v in [[1.7,2.1],[1.7,3.2,4.6],[2,2]]:
            for sh in (False,True):self.assertAlmostEqual(sum(fair(v,sh)),1)
        self.assertIsNone(fair([3,3],True))
        self.assertAlmostEqual(fair([1.7,2.1],True)[0],.5*(1+1/1.7-1/2.1))
        self.assertEqual(fair([2,3,6])[0],Q(1,2))

    def test_inclusivo_y_desempate(self):
        for t in [2,5,8]:
            x=Q(100+t,50)
            self.assertEqual(pick((Q(1,2),)*2,(x,x),t)[0],0)
            self.assertIsNone(pick((Q(1,2),)*2,(x-Q(1,10000),)*2,t)[0])
        self.assertEqual(pick((Q(1,3),)*3,(3,4,4),5)[0],1)

    def test_bloquear_uso_cierre(self):
        p=preview(dict(ROW,MaxH=None,MaxCH=9,B365A=None,B365CA=50),SEASONS[0],'1X2')
        for rule in ['R1','R2']:
            self.assertEqual(decide(p,rule,2,'avg_prop')[2],'sin_precio_previo')

    def test_goles_y_signo(self):
        self.assertEqual(e.scores(ROW),{'1X2':0,'OU25':1})
        self.assertEqual(e.scores(dict(HG='1',AG='2',Res='A')),{'1X2':2,'OU25':0})
        self.assertIsNone(e.scores(dict(HG='',AG='',Res='')))
        with self.assertRaises(ValueError):e.scores(dict(ROW,FTR='X'))

    def test_sin_duplicados(self):
        with self.assertRaises(ValueError):index([(K,{}),((K[0],'18:00',*K[2:]),{})])
        with self.assertRaises(ValueError):index([((*K[:3],'A','A'),{})])

    def test_archivo_y_sello(self):
        day='2026-12-21'
        raw=dict(hasta='2026-12-20',corte=day,probabilidad=[.6,.3,.1])
        p=v2prob(raw,day)
        self.assertGreater(p[0],.6)
        with self.assertRaises(ValueError):v2prob(dict(raw,hasta=day),day)
        row=dict(inicio=day+'T14:00:00Z',emitido=day+'T11:00:00Z',V2=raw,
                 V2_cal=dict(probabilidad=p,version='V2-T080',emitido=day+'T12:00:00Z'))
        self.assertEqual(v2prob(row,day,True),p)
        row['V2_cal']['emitido']=row['inicio']
        with self.assertRaises(ValueError):v2prob(row,day,True)

    def test_r3_no_requiere_consenso(self):
        p=preview(dict(ROW,AvgH=None),SEASONS[2],'1X2',(.7,.2,.1))
        self.assertEqual(decide(p,'R3',5,'avg_prop')[0],0)

    def test_minimo_y_aislamiento(self):
        def row(n,roi,year=SEASONS[0],t=5):
            return dict(temporada=year,liga='TOTAL',regla='R1',mercado='1X2',metodo='avg_prop',
                        universo='propio',umbral_pct=t,liquidadas=n,roi_pct=roi)
        self.assertIsNone(select([row(299,50)])['R1'])
        train=[row(299,100,t=8),row(300,-5),row(400,-5,t=2)]
        self.assertEqual(select(train),dict(R1=['1X2',2],R2=None))
        self.assertEqual(select(train),select(train+[row(800,1000,y,8) for y in SEASONS[1:]]))
        self.assertEqual(len(list(e.configs(SEASONS[0],{}))),12)
        self.assertEqual(list(e.configs(SEASONS[1],{'R1':None,'R2':None})),[])

    def test_no_repetir(self):
        with TemporaryDirectory() as d:
            e.reserve(Path(d),{})
            with self.assertRaises(FileExistsError):e.reserve(Path(d),{})

    def test_trayectoria(self):
        blocks=[[-1,-1,3,-1],[],[-1,2,-1,-1],[.5,-1]]
        idx=draws(4,100)
        dd,seq=paths(blocks,idx)
        for j,rep in enumerate(idx):
            z=trajectory(sum([blocks[i] for i in rep],[]))
            self.assertEqual((dd[j],seq[j]),z[2:4])
        np.testing.assert_equal(idx,np.random.default_rng(2627).integers(4,size=(100,4)))

    def test_fechas_completas(self):
        items=[((d,'15:00','D1',i,'x'),i,2.,None) for d in ('a','b') for i in (0,1)]
        a=metrics(['a','b'],items,200)
        self.assertEqual((a['roi_pct_inf95'],a['roi_pct_sup95']),(0.,0.))
        self.assertEqual(a['replicas_sin_clv'],200)
        z=metrics(['a','b'],[],100)
        self.assertIsNone(z['roi_pct'])
        self.assertEqual(z['replicas_sin_liquidaciones'],100)
        self.assertIsNone(metrics(['a'],items[:2],100)['roi_inf975'])

    def test_bonferroni(self):
        a=np.arange(101.)
        self.assertEqual(limits(a,3,True),[1.25,98.75])
        row=dict(temporada=SEASONS[1],regla='R1',metodo='avg_prop',universo='propio',liga='TOTAL',
                 liquidadas=300,fechas_liquidadas=3,fechas_clv=2,roi_inf975=.01,clv_pct=.01)
        self.assertTrue(passes(row))
        for changes in (dict(regla='R3'),dict(liquidadas=299),dict(roi_inf975=0),dict(clv_pct=None),
                        dict(clv_pct=0),dict(metodo='avg_shin'),dict(liga='E0')):
            self.assertFalse(passes(row|changes))

    def test_calibracion(self):
        obs={('1X2','1','2-3'):[('a',.4,1),('b',.4,0)]}
        row=calibration(['a','b'],obs,100)[0]
        self.assertAlmostEqual(row['brecha_pp'],10)

    def test_fases_sinteticas(self):
        with TemporaryDirectory() as tmp, patch.object(e,'OUT',Path(tmp)/'out'), patch.object(e,'WORK',Path(tmp)/'priv'):
            def mock(year,stage):
                if stage=='real':return [(K,dict(FTHG='2',FTAG='0',FTR='H'))]
                return [(K,ROW)]
            with patch.object(e,'records',mock),patch.object(e,'archive',lambda p:{K:(.5,.3,.2)}):
                for stage in e.STAGES:e.run(stage)
                with self.assertRaises(ValueError):e.run('confirmacion')
                config=json.loads((e.OUT/'confirmacion'/'cierre.json').read_bytes())
                self.assertEqual(config['confirmacion'],dict(R1='inevaluable',R2='inevaluable'))
