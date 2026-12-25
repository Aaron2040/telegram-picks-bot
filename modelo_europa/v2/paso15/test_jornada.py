from . import jornada as job, datos_ciclo as data, registro as r, politica as pol, puntuacion as met, cuotas
import unittest,tempfile
from pathlib import Path

class TestJornada(unittest.TestCase):
    def setUp(self):
        self.g=dict(liga='Premier League',fecha='2026-12-26',jornada=17,local='A',visita='B',real=None)
        self.t=r.parse('2026-12-23T12:00Z')
        self.start='2026-12-26T12:30:00.000000Z'
        self.game=dict(date='2026-12-26',gw=17,time='13:30',home='A',away='B',ft_home=2,ft_away=0,ft_result='H')
        self.folder='ENG_1_premier-league'
        self.v=dict(probabilidad=[.6,.2,.2],hasta='2026-12-22',corte='2026-12-23',estimacion=[[2],[1]],
                    marcadores=[dict(local=a,visita=b) for a,b in [(2,0),(2,1),(1,1)]])
        self.g['movil']=self.v
        self.k=r.gid(self.g)
        self.sched={r.ident(self.g):self.start}
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        self.after=r.parse('2026-12-27T12:00Z')
        self.rule=dict(pol.POLICY,utc=r.iso(self.t))
        self.rows=job.prepare([self.g],{r.ident(self.g):self.v},[],self.sched,self.path,lambda:self.t)
    def verify(self,items):
        return data.verify({self.folder:dict(fixtures=[],results=items)},r.wide(self.rows),self.after)
    def test_duplicates(self):
        self.assertEqual(len(self.rows),2)
        self.assertEqual(job.prepare([self.g],{r.ident(self.g):self.v},self.rows,self.sched,self.path/'next',lambda:self.t),[])
    def test_change(self):
        for items in [[],[self.game|dict(time='14:30')],[self.game|dict(date='2026-12-25')],[self.game,self.game|dict(ft_home=3)],[self.game|dict(home='B',away='A')]]:
            _,final,bad,_=self.verify(items)
            self.assertFalse(final);self.assertIn(self.k,bad)
    def test_no_score_before(self):
        with self.assertRaises(ValueError):data.verify({self.folder:dict(fixtures=[],results=[self.game])},{},self.t)
    def test_metrics(self):
        _,final,exc,_=self.verify([self.game])
        cap=cuotas.capture(self.rows[0],dict(at=r.iso(self.t),book='bet365',odds=[2,3,4]),self.t)
        report=met.report(self.rows+[cap],final,self.rule,exc,self.after)
        for m in ['V2','H','mercado']:
            self.assertEqual(report['mismos_con_cuota'][m]['n'],1)
        self.assertEqual(report['papel']['saldo'],1.)
        self.assertAlmostEqual(report['globales']['H']['rps'],.1)
        self.assertEqual(report['globales']['V2']['top3'],1)
        self.assertIsNone(report['globales']['mercado']['top3'])
        self.assertIn('Alta',report['desglose']['V2']['confianza'])
    def test_atomic(self):
        dest=job.atomic(self.path/'out',lambda d:job.save(d/'ok.json',1))
        def fail(d):
            job.save(d/'bad.json',2)
            raise OSError('red')
        with self.assertRaises(OSError):job.atomic(self.path/'out',fail)
        self.assertEqual(list((self.path/'out').iterdir()),[dest])
        self.assertEqual((dest/'ok.json').read_text(),'1')
