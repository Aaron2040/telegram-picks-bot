from . import registro as r, cuotas as q, politica as pol
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import timedelta

class Reglas(unittest.TestCase):
    def setUp(self):
        self.t=r.parse('2026-12-23T18:00Z')
        self.end=r.parse('2026-12-26T12:30Z')
        self.rule=dict(pol.POLICY,utc=r.iso(self.t))
        self.base=dict(id='foo',inicio=r.iso(self.end),emitido=r.iso(self.t),
                       V2_cal=dict(emitido=r.iso(self.t),probabilidad=[.5,.3,.2]))
    def cap(self,o,day,book='bet365',age=0):
        t=self.t+timedelta(hours=day)
        return q.capture(self.base,dict(at=r.iso(t-timedelta(hours=age)),book=book,odds=o),t)
    def test_times(self):
        self.cap([2,3,4],66.499)
        for d in [66.5,67]:
            with self.assertRaises(ValueError):self.cap([2,3,4],d,age=40)
        with self.assertRaises(ValueError):self.cap([2,3,4],5,age=-1)
    def test_fair(self):
        a,b,c=[self.cap(od,1,k) for k,od in zip('abc',[[2,4,4],[4,2,4],[4,4,2]])]
        cp=pol.last(self.base,[c,a,b,b,b])
        self.assertEqual(len(cp),3)
        self.assertEqual(pol.market(cp),[1/3]*3)
    def test_unique(self):
        c=[self.cap([8,4,3],1,'Otro'),self.cap([2.1,3,4],2)]
        self.assertIsNone(pol.entry(self.base,c,self.rule))
        c+=[self.cap([2.2,4,2],3),self.cap([4,2,3],4),self.cap([5,6,8],5,age=3)]
        row=pol.entry(self.base,c,self.rule)
        self.assertEqual((row['signo'],row['cuota']),('X',4))
        self.assertEqual(pol.settle(row,1,pol.last(self.base,c))['clv'],1)
        self.assertEqual(pol.settle(row,0,pol.last(self.base,c))['saldo'],-1)
    def test_no_backfill(self):
        self.assertIsNone(pol.entry(self.base,[self.cap([8,4,3],-2),self.cap([2,3,4],-1)],self.rule))
        with TemporaryDirectory() as d:
            f=Path(d)/'abc.jsonl'
            self.assertEqual(pol.policy(f,True),pol.policy(f,True))
            self.assertEqual(len(r.records(f)),1)
