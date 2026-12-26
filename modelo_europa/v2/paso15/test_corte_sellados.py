import math
import unittest
from datetime import timedelta
from . import corte_sellados as c

START = c.r.parse('2026-12-26T15:00Z')
EARLY = START - timedelta(hours=2)
NOW = START + timedelta(hours=3)
ITEM = dict(inicio=c.r.iso(START), emitido=c.r.iso(EARLY))
P = dict(probabilidad=[.6, .3, .1], marcadores=[
    dict(local=1, visita=0), dict(local=0, visita=0), dict(local=2, visita=0)],
    estimacion=[[1.2, 12.4], [.8, 10.7]])
ACTUAL = [[2, 12], [0, None]]


def fixture(done):
    teams = [dict(team=dict(displayName=n, id=i), score=str(i), homeAway=s)
             for i, n, s in [(0, 'Leeds United', 'away'), (2, 'Aston Villa', 'home')]]
    status = dict(type=dict(completed=done, name='STATUS_FULL_TIME' if done else 'STATUS_IN_PROGRESS'))
    comp = dict(date=ITEM['inicio'], id='42', competitors=teams, status=status)
    return dict(date=ITEM['inicio'], status=status, competitions=[comp], id='42')


class TestCorte(unittest.TestCase):
    def test_score(self):
        row = c.score('V2', P, ACTUAL)
        self.assertTrue(row['sign'] and row['top3'])
        self.assertFalse(row['top1'])
        self.assertAlmostEqual(row['loss'], -math.log(.6))
        self.assertAlmostEqual(row['rps'], .085)
        self.assertEqual(len(row['errors'][1]), 1)
        self.assertAlmostEqual(row['errors'][1][0], .4)
        self.assertAlmostEqual(c.score('V2', P, [[0], [0]])['rps'], .185)
        self.assertAlmostEqual(c.score('V2', P, [[0], [1]])['rps'], .585)

    def test_only_goals(self):
        for name, k in [('M1', 'medias'), ('R1.1', 'goles')]:
            row = c.score(name, dict(P, **{k: [1, 0]}), ACTUAL)
            self.assertEqual(dict(row['errors']), {0: [1, 0]})

    def test_strict_kickoff_and_first_capture(self):
        market = dict(ITEM, captura=c.r.iso(EARLY - timedelta(minutes=20)), M1=P)
        late = dict(market, emitido=ITEM['inicio'])
        self.assertFalse(c.eligible(late, START))
        self.assertEqual(c.market([late], ITEM), (None, False))
        second = dict(market, M1={'different': True}, captura=c.r.iso(EARLY - timedelta(minutes=5)))
        self.assertEqual(c.market([second, market], ITEM), (P, True))
        sync = dict(second, captura=ITEM['emitido'])
        self.assertEqual(c.market([second, sync, market], ITEM), (sync['M1'], False))

    def test_ft_only_and_idempotent(self):
        games = {('Premier League', START, 'Aston Villa', 'Leeds'): ('k', {'V2': P}, False)}
        running = fixture(False)
        self.assertEqual(c.finals(games, NOW, {}, get=lambda url: {'events': [running]}), {})
        event = fixture(True)
        def get(url):
            return {'events': [event]} if 'scoreboard' in url else {'header': event}
        cache = c.finals(games, NOW, {}, get=get)
        self.assertEqual(cache['k']['stats'][0][0], 2)
        self.assertEqual(c.finals(games, NOW, cache, get=get), cache)
        with self.assertRaises(ValueError):
            c.finals(games, NOW, cache, get=lambda url: {'events': []})
        text = c.report(games, cache, NOW)
        self.assertIn('| V2 | 1 | 1 (100,0 %)', text)
        self.assertIn('| V2 | 0 |', text)
        self.assertNotIn('Aston Villa', text)

    def test_different_time_or_sides(self):
        event = fixture(True)
        self.assertIsNone(c.find([event], 'eng.1', EARLY, 'Aston Villa', 'Leeds'))
        self.assertIsNone(c.find([event], 'eng.1', START, 'Leeds', 'Aston Villa'))
        with self.assertRaises(ValueError):
            c.find([event, event], 'eng.1', START, 'Aston Villa', 'Leeds')

    def test_conflict(self):
        e = fixture(True)
        other = fixture(True)
        other['competitions'][0]['competitors'][0]['score'] = '3'
        with self.assertRaises(ValueError):
            c.detail(e, {'header': other})
        self.assertIsNone(c.detail(e, {'header': fixture(False)}))
