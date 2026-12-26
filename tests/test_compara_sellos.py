import unittest
from tools import lab_finales as lab

class Comparacion(unittest.TestCase):
    def test_reloj(self):
        game=dict(liga='Serie A',fecha='2026-12-30',jornada=18,local='A',visita='B',real=[[2],[0]])
        p=dict(estimacion=[[1],[1]],probabilidad=[.5,.2,.3],marcadores=[{'local':1,'visita':1}]*3)
        b=dict(partido=list(lab.r.ident(game)),emitido='2026-12-29T10:00Z',inicio='2026-12-30T15:00Z',
               H=p,V2=p,V2_cal=dict(emitido='2026-12-29T10:15Z',probabilidad=[.7,.1,.2]))
        t=lab.comparison(game,b,b['inicio'])
        self.assertEqual(t['V2']['probabilidad'],[.7,.1,.2])
        self.assertEqual(t['Híbrido J2']['probabilidad'],[.5,.2,.3])
        self.assertIsNone(lab.comparison(game,b,'2026-12-30T16:00Z'))
        self.assertIsNone(lab.comparison(dict(game,real=None),b,b['inicio']))
        b['V2_cal']['emitido']=b['inicio']
        self.assertIsNone(lab.comparison(game,b,b['inicio']))
