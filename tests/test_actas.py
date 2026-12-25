import sys
import unittest
from collections import defaultdict
from pathlib import Path
import tempfile
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
import actas
import fichas


class TestActas(unittest.TestCase):
    def test_fix_only_for_confirmed(self):
        k=next(iter(actas.FIXES))
        with tempfile.TemporaryDirectory() as d:
            def corner(code,score,n):
                r={'ft_home':score,'ft_away':'1','home_corners':n}
                return actas.reconcile(code,[r],'results',Path(d),lambda f,r:k)[0]['home_corners']
            self.assertEqual(corner('GER_1','4','7'),'6')
            self.assertEqual(corner('GER_1','4','8'),'8')
            self.assertEqual(corner('GER_1','0','7'),'7')
            self.assertEqual(corner('ENG_1','4','7'),'7')

    def test_no_goal_or_number_leak_and_subs(self):
        previous={'name':'Jugador','goals':'0','starter':'1','jersey':'11'}
        past={'Uno':[{'x':previous}],'Dos':[]}
        prior={('Uno','x'):[previous]}
        now=[{'x':dict(previous,goals='2',jersey='9'),'y':dict(previous,name='Nuevo',starter='0')},{}]
        date='2026-10-05'
        def predict(current):
            targets=defaultdict(list)
            game=dict(local='Uno',visita='Dos',fecha=date,players=[])
            cards=fichas.make_cards(game,current,past,prior,{('Uno','x'):('11','2026-09-25')},
                                     defaultdict(list),targets,[])
            return cards,targets[date][0][0]
        after,x=predict(now)
        before,y=predict([{},{}])
        self.assertEqual(x,y)
        self.assertEqual(after[0]['shirt'],'11')
        self.assertEqual(after[0]['matchShirt'],'9')
        self.assertEqual(after[0]['stats'][-1][1],2)
        self.assertEqual(after[0]['stats'][-1][0],before[0]['stats'][-1][0])
        self.assertIsNone(before[0]['stats'][-1][1])
        self.assertTrue(after[1]['played'])
        self.assertFalse(after[1]['before'])
        self.assertFalse(after[1]['starter'])
        self.assertIsNone(after[1]['stats'][-1][0])

    def test_probability_is_finite(self):
        x=np.array([[0.,1.],[1.,1.]]*100)
        y=np.array([0.,1.]*100)
        low,high=fichas.fit_goals(x,y,x[:2])
        self.assertTrue(0<low<high<1)
