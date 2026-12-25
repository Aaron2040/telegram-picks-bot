import unittest
from unittest.mock import patch

import numpy as np
from modelo_europa import principales as p
from modelo_europa import umbrales as u


class TableLeader(unittest.TestCase):
    def setUp(self):
        self.mu = [[1.3, 14, 4, 3, 12.7], [1, 9, 3, 5, 10.6]]
        self.model = dict(estimacion=self.mu, probabilidad=[.35, .3, .35])
        self.sample = np.zeros((10, 2, 5), dtype=np.int32)
        self.sample[:,0,4] = [9,10,11,12,13,13,13,14,14,16]
        self.line = dict(stat=4,side=0,line=9.5,n=10,lineHits=9,over=True)

    def test_threshold_and_green_at_boundary(self):
        picks = p.markets(self.model, [self.line], self.sample)
        pick = next(c for c in picks if c['stat']==4)
        self.assertEqual((pick['target'],pick['line'],pick['prob']), (13,12.5,.6))
        self.assertTrue(pick['best'] and pick['reference'])
        for v in [12,13,14]:
            game = dict(real=[[0,0,0,0,v],[1,0,0,0,12]])
            self.assertEqual(p.outcome(game,pick),(v,v>=13))
        self.assertEqual(self.line['line'],9.5)
        self.assertEqual([c['stat'] for c in picks if c['best']],['doble',4])

    def test_under_uses_inclusive_target(self):
        line = dict(self.line,line=15.5,over=False)
        pick = next(c for c in p.markets(self.model,[line],self.sample) if c['stat']==4)
        self.assertEqual((pick['line'],pick['prob'],pick['reference']),(13.5,.7,False))
        self.assertEqual(p.outcome(dict(real=[[0,0,0,0,13],[0]*5]),pick),(13,True))

    def test_non_numeric_winner_is_unchanged(self):
        pr=[.85,.10,.05]
        with patch.object(u,'get_counts',side_effect=AssertionError):
            self.assertEqual(p.markets(dict(self.model,probabilidad=pr),[self.line]),p.rank([self.line],pr))

    def test_round_total_after_summing(self):
        other = [r[:] for r in self.mu]
        other[0][4],other[1][4] = 10.4,9.4
        self.sample[:,1,4] = 7
        picks=p.markets(dict(self.model,medias=other),[dict(self.line,side=2)],self.sample)
        self.assertEqual(next(c['target'] for c in picks if c['stat']==4),20)

    def test_recalibrated_throw_ins(self):
        throws=p.throw_lines([16,16],[[12,13],[20,19]]*14)
        pick=next(c for c in p.markets(dict(self.model,_saques=throws),[]) if c.get('reference'))
        self.assertEqual((pick['target'],pick['over'],pick['prob']),(32,False,.5))
        self.assertEqual(p.outcome(dict(real=[[0],[1]],bandas=dict(real=[17,15])),pick),(32,True))
        self.assertIsNone(p.outcome(dict(real=[[0],[0]]),pick)[1])

    def test_same_seed_cache_does_not_read_result(self):
        pr = dict(self.model, key='j120', real=[[0],[0]])
        self.assertEqual(u.signature(pr,100),u.signature(dict(pr,real=[[3],[0]]),100))
        self.assertNotEqual(u.signature(pr,100),u.signature(dict(pr,medias=[[0],[1]]),100))

    def test_throw_ins_use_only_prior_matches_including_opening_round(self):
        prior = [dict(liga='L',jornada=1,fecha='2026-08-09',sinPrevia=True,
                      bandas={'real':[17,24]}) for _ in range(24)]
        game = dict(liga='L',jornada=2,fecha='2026-08-15',v2={'key':'v7'},
                    bandas={'real':[0,50],'previsto':[18,21]})
        p.prepare(dict(games=prior+[game]))
        self.assertEqual(game['v2']['_saques'][0]['n'],24)
        self.assertEqual(game['v2']['_saques'],game['_saques'])
