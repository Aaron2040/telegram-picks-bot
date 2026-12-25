import unittest
from types import SimpleNamespace
from unittest.mock import patch
from tools import lab_v2


class FixtureJoin(unittest.TestCase):
    def setUp(self):
        self.identity = dict(fecha='2026-12-26', local='Aston Villa', visita='Leeds',
                             liga='Premier League', jornada=17)
        self.row = dict(self.identity, estimacion=[[1.2],[.9]], hasta='2026-12-21',
                        corte='2026-12-22', generado_con='2026-12-22', equipos=[],
                        marcadores=[dict(local=1,visita=0)], probabilidad=[.4,.35,.25])
        self.extra = dict(self.identity, bandas=dict(real=[10,14], previsto=[20,16]))

    def attach(self, rows, extras):
        data=dict(season='2627',size=10000)
        item=dict(self.identity, key='g19', real=None)
        bundle=dict(temporada='2627', juegos=rows, extras=extras, comparacion={},hasta='2026-12-22')
        games={'g19':item}
        with patch.object(lab_v2,'load',return_value=bundle):
            lab_v2.attach(data,games,{'g19':[],'cards:g19':[]},42)
        return item

    def test_rescheduled_identifier_without_mixing_teams(self):
        item=self.attach({'g45':self.row},{'g45':self.extra})
        self.assertIn('v2',item)
        self.assertEqual(item['v2']['probabilidad'],[.4,.35,.25])
        self.assertIsNone(item['bandas']['real'])
        self.assertEqual(item['bandas']['previsto'],[20,16])

    def test_ambiguous_or_changed_fixture_does_not_match(self):
        for change in (dict(fecha='2026-12-27'),dict(jornada=16),dict(liga='Liga'),
                       dict(local='Leeds',visita='Aston Villa')):
            item=self.attach({'g45':dict(self.row,**change)}, {})
            self.assertNotIn('v2',item)
        item=self.attach({'g45':self.row,'g46':self.row}, {})
        self.assertNotIn('v2',item)

    def test_same_day_data_not_attached(self):
        self.assertNotIn('v2',self.attach({'g45':dict(self.row,hasta='2026-12-26')},{}))


class TrainingArchive(unittest.TestCase):
    def test_fit_excludes_target_and_games_of_same_round(self):
        import importlib.util
        self.assertIsNotNone(importlib.util.find_spec("modelo_europa.v2.goles_zip"),
                             "Falta el modelo de goles independiente")
        from modelo_europa.v2.goles_zip import Modelo
        from datetime import date, timedelta
        match=lambda when,week,result: SimpleNamespace(day=when,league='Liga',week=week,
            clubs=('uno','dos'),score=result,panel={'real':[[result[0],13,4],[result[1],10,3]]})
        games=[match(str(date(2025,10,1)+timedelta(days=i)),0,(1,1)) for i in range(35)]
        target=match('2026-12-23',5,(0,0))
        expected=Modelo(games,2026).predict(target,'2026-12-23')
        self.assertIsNotNone(expected)
        extra=[match('2026-12-21',5,(8,0)),match('2026-12-22',6,(10,0)),target,
               match('2026-12-24',4,(7,0))]
        observed=Modelo(games+extra,2026).predict(target,'2026-12-23')
        self.assertAlmostEqual(expected[0],observed[0])
        self.assertAlmostEqual(expected[1],observed[1])
        earlier=Modelo(games+[match('2026-12-20',4,(6,0))],2026).predict(target,'2026-12-23')
        self.assertGreater(earlier[0],observed[0])
