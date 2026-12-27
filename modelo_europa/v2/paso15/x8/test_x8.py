import unittest
from copy import deepcopy
from datetime import date,timedelta
import numpy as np

from . import motor as m
from .evaluar import paired,gate,measure


def fixture(idx,a='A',b='B',lg='ENG'):
    return dict(y=2023 if idx<12 else 2024,lg=lg,teams=(a,b),
                day=date(2023,11,1)+timedelta(days=idx) if idx<12 else date(2024,8,1)+timedelta(days=idx),
                actual={'goles':(idx%3,(idx+1)%3),'arco':(4,3)})


class Controls(unittest.TestCase):
    def setUp(self):
        self.games=[fixture(i) for i in range(16)]
        self.games.insert(13,fixture(12,'C','D'))

    def test_unchanged_until_tomorrow(self):
        changed=deepcopy(self.games)
        for i in (12,13,16):
            changed[i]['actual']=dict(goles=(9,0),arco=(23,0))
        for v in m.NAMES[1:]:
            a,b=[m.arrays(m.features(g),v) for g in (self.games,changed)]
            np.testing.assert_equal(a[:14],b[:14])
            self.assertNotEqual(a[14,0],b[14,0])
            if v=='X8-B':self.assertNotEqual(a[14,-1],b[14,-1])
        base,mut=[m.features(g) for g in (self.games,changed)]
        p,q=[m.poisson(g[:12],g[12:]) for g in (base,mut)]
        np.testing.assert_allclose(p[:2],q[:2],atol=1e-11)
        self.assertGreater(abs(p[2]-q[2]).max(),1e-4)

    def test_no_lookahead_with_new_club(self):
        short=m.features(self.games[:12]+[fixture(12)])
        full=m.features(self.games[:12]+[fixture(12),fixture(13,'P','Q')])
        np.testing.assert_allclose(m.poisson(short[:12],short[12:]),m.poisson(full[:12],full[12:])[:1])
        self.assertEqual(full[-1][1][:5],[0]*5)
        self.assertTrue(np.isnan(full[-1][2]).all())

    def test_six_only_for_ratings(self):
        first=fixture(2)
        first['day']=date(2023,8,23)
        first['actual']['goles']=(1,0)
        row,=m.features([first,fixture(3)])
        step=.06*3*np.log10(2)
        np.testing.assert_allclose(row[1][:4],[step,step*.6,-step*.6,-step])
        self.assertTrue(np.isnan(row[2]).all())
        self.assertTrue(m.warm(dict(first,day=date(2023,10,3),teams=('Luton','Burnley'))))
        self.assertFalse(m.warm(dict(first,day=date(2024,1,1))))

    def test_missing_is_not_zero(self):
        self.games[1]['actual'].pop('arco')
        rows=m.features(self.games)
        self.assertTrue(np.isnan(rows[5][2][2]))
        self.assertEqual(rows[7][2][2],4)
        self.assertEqual(rows[7][2][3],3)

    def test_forbidden_inputs(self):
        for year in (2025,2026):
            with self.assertRaises(ValueError):m.features([dict(fixture(0),y=year)])
        with self.assertRaises(ValueError):m.features(self.games[::-1])
        with self.assertRaises(ValueError):m.features([fixture(0),fixture(0)])
        rows=m.features(self.games)
        with self.assertRaises(ValueError):m.estimator(rows,'X8-A',3,100)
        with self.assertRaises(ValueError):m.choose(rows[:12],rows[12:],rows[-1][0]['day'])

    def test_metrics_and_gate(self):
        p=m.calibrated(np.log([[.4,.3,.3]]),1)
        self.assertAlmostEqual(m.observation(p,np.array([0]))[0,0],.225)
        obs=np.ones((3,13))
        self.assertTrue(np.all(paired(['a','a','b'],[obs,obs])[0]==0))
        self.assertFalse(gate(0,-.1))
        self.assertFalse(gate(-.1,.0001))
        self.assertTrue(gate(-.01,0))

    def test_reporting_synthetic(self):
        test=[]
        for i in range(2):
            test.extend(m.features([fixture(i,lg=lg)])[0] for lg in m.LEAGUES)
        for _,_,s in test:s[:]=[2.]*8
        p=np.tile([.5,.3,.2],(len(test),1))
        rows,cal=measure(test,[p]*3)
        self.assertEqual(len(rows),36)
        self.assertEqual(len(cal),360)
        self.assertEqual(rows[1]['rps_sup'],0)
