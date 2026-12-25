from . import variables as v, registro as r

import unittest

class TestVariables(unittest.TestCase):
    def setUp(self):
        self.t=r.parse('2026-12-26T11:30Z')
        self.b=dict(id='k',inicio='2026-12-26T12:30Z')
    def test_no_future(self):
        for day in ['2026-12-26','2026-12-27',None]:
            with self.assertRaises(ValueError):v.validate(self.b,'posesion',[45,55],'ref',self.t,day)
        with self.assertRaises(ValueError):v.validate(self.b,'arbitro','Ref','src',r.parse(self.b['inicio']))
    def test_lineup(self):
        with self.assertRaises(ValueError):v.validate(self.b,'once',[['x']*11,['y']*11],'ref',self.t)
        data=v.validate(self.b,'once',[list(range(1,12)),list(range(12,23))],'ref',self.t)
        counts=v.coverage({'k':self.b},[data,data])
        self.assertEqual(counts['once']['porcentaje'],100)
        self.assertEqual(counts['ataques']['n'],0)
    def test_statement(self):
        with self.assertRaises(ValueError):v.validate(self.b,'declaracion',dict(autor='DT',texto='abc'),'ref',self.t)
        self.assertEqual(v.validate(self.b,'arbitro','Nombre','ref',self.t)['utc'],r.iso(self.t))
