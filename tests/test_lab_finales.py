import json
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import lab_finales, admin_lab
from modelo_europa.v2.paso15 import finales_panel as fp, registro as r


class PanelFinalesTest(unittest.TestCase):
    def test_espera_hasta_el_final_probable(self):
        t=r.parse('2026-12-26T15:00Z')
        fixtures={'1':('Premier League',t,'A','B')}
        calls=[]
        fp.refresh(fixtures,{},t+timedelta(minutes=94),calls.append)
        self.assertEqual(calls,[])
        fp.refresh(fixtures,{},t+timedelta(minutes=95),calls.append)
        self.assertEqual(len(calls),1)

    def test_outage_and_non_final(self):
        kickoff = r.parse('2026-12-26T15:00Z')
        games = {k: (league, kickoff, 'A', 'B') for k, league in
                 [('1', 'Premier League'), ('2', 'Bélgica'), ('3', 'Serie A')]}
        games['4'] = ('Ligue 1', kickoff + timedelta(days=1), 'A', 'B')
        teams = [dict(homeAway=side, team=dict(id=name, displayName=name), score='1')
                 for name, side in [('A', 'home'), ('B', 'away')]]
        status = {'type': {'name': 'STATUS_FULL_TIME', 'completed': True}}
        comp = dict(id='42', date=r.iso(kickoff), competitors=teams, status=status)
        event = dict(comp, competitions=[comp])
        def fetch(url):
            if '/bel.1/' in url:
                raise TimeoutError
            if '/ita.1/' in url:
                return dict(events=[dict(event, status={'type': {'completed': False}})])
            if 'summary' in url:
                return dict(header=event)
            return dict(events=[event])
        saved = {'2': dict(event='41', start=r.iso(kickoff))}
        rows, errors = fp.refresh(games, saved, kickoff+timedelta(hours=2), fetch)
        self.assertEqual(set(rows), {'1', '2'})
        self.assertEqual(rows['2'], saved['2'])
        self.assertEqual(len(errors), 1)
        self.assertIsNone(rows['1']['stats'][0][1])

    def test_capa(self):
        g = dict(liga='Premier League', jornada=17, fecha='2026-12-26', local='A',
                 visita='B', key='g1', real=None, v2={'probabilidad':[.2,.3,.5]},
                 posesion={'previsto':[48,52]}, bandas={'previsto':[20,20]})
        card = dict(club=0, name='José', before=True, stats=[[.6, None, .7, 1, .52]])
        players = {'cards:g1':[card]}
        data = dict(games=[g])
        item = dict(start='2026-12-26T15:00Z', stats=[[2]+[None]*9+[52.1,None],
                    [0]+[None]*9+[47.9,None]], players=[dict(name='Jose', club=0, starter=True,
                    matchShirt='10', own=0, values=[3])])
        with TemporaryDirectory() as folder, patch.object(lab_finales,'CACHE',Path(folder)/'cache.json'):
            lab_finales.CACHE.write_text(json.dumps({'rows':{r.gid(g):item}}))
            with patch.object(r,'now',return_value=r.parse('2026-12-26T13:00Z')):
                lab_finales.attach(data,players)
            self.assertIsNone(g['real'])
            with patch.object(r,'now',return_value=r.parse('2026-12-26T17:00Z')):
                lab_finales.attach(data,players)
                self.assertEqual(g['real'][0][0],2)
                self.assertEqual(g['posesion'],dict(previsto=[48,52],real=[52.1,47.9]))
                self.assertEqual(card['stats'][0],[.6,3,.7,1,.52])
                self.assertEqual(g['v2']['probabilidad'],[.2,.3,.5])
                g['real']=[[3],[0]]
                lab_finales.attach(data,players)
                self.assertEqual(g['real'],[[3],[0]])

    def test_private(self):
        with self.assertRaises(ValueError):
            admin_lab.payload('/modelo/finales', {'id':3}, 42)

    def test_no_guess_on_duplicate_names(self):
        a = dict(club=0,name='David',played=False)
        cards = [a,deepcopy(a)]
        lab_finales.attach_players(cards,[dict(a,values=[3],starter=True,own=0,matchShirt='7')])
        self.assertFalse(cards[0]['played'] or cards[1]['played'])
        self.assertFalse(cards[2]['before'])
        self.assertEqual(cards[2]['stats'][0][1],3)
