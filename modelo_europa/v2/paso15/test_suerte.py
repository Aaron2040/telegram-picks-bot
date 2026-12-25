import unittest
from . import registro as r, politica as p, cuotas as q, suerte
from tools import admin_lab
class TestSuerte(unittest.TestCase):
    def test_separate(self):
        t=r.parse('2026-12-23T12:00Z')
        v=dict(emitido=r.iso(t),probabilidad=[.55,.25,.2])
        b=dict(id='g',tipo='base',emitido=r.iso(t),inicio='2026-12-26T12:30Z',partido=['L','2026-12-26',3,'A','B'],V2_cal=v)
        cap=q.capture(b,dict(book='bet365',odds=[2,4,5.1],at=r.iso(t)),t)
        rules=dict(p.POLICY,utc=r.iso(t))
        old=p.entry(b,[cap],rules)
        self.assertEqual(old['signo'],'1')
        res=suerte.build([b,cap],{'g':[0,1]},[],rules,r.parse('2026-12-27T12:00Z'))
        self.assertEqual(res['lista'][0]['signo'],'2')
        self.assertEqual(res['resumen']['esperados'],.2)
        self.assertAlmostEqual(res['resumen']['saldo'],4.1)
        self.assertEqual(old,p.entry(b,[cap],rules))
        self.assertFalse(suerte.build([b,cap],{},['g'],rules,t)['lista'])
    def test_private(self):
        with self.assertRaises(ValueError):admin_lab.payload('/modelo/suerte',dict(id=1),2)
