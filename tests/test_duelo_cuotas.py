import os
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
import time
import sys
from pathlib import Path
import numpy as np
from tools import cuotas as q,admin_lab
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
from duelo import train

class TestOdds(unittest.TestCase):
    def test_region_and_market(self):
        entries=[{'name':'A','sites':[{'zones':['Centro'],'url':'https://example.org'}]},
                 {'name':'B','sites':[{'zones':['Sur'],'url':'https://example.org'}]}]
        books=[dict(name=x,bets=[{'name':'Match Winner','values':[{'value':'Home','odd':'2.30'},{'value':'Away','odd':'2.60'}]},
            {'name':'Goals Over/Under','values':[{'value':'Over 2.5','odd':'4.20'}]}]) for x in ('A','B')]
        events=[dict(kind='outcome',option=2),dict(kind='total',stat=0,option=3)]
        self.assertEqual(q.quotes(books,q.allowed(entries,'Sur'),events),[[dict(book='B',price='2.60')],[]])
        self.assertFalse(q.allowed(entries,''))
        with self.assertRaises(ValueError):
            admin_lab.payload('/modelo/cuotas/d1/PE/0',{'id':2},1,catalog={'PE':entries})

    def test_fixture_ambiguous_rejected(self):
        g=dict(liga='Premier League',local='Chelsea',visita='Aston Villa',fecha='2026-12-21')
        r=dict(fixture=dict(date='2026-12-21T20:00:00Z',status=dict(short='NS'),id=5),
               league=dict(id=39,season=2026),teams=dict(home=dict(name='Chelsea'),away=dict(name='Aston Villa')))
        self.assertEqual(q.match_fixture(g,2026,[r])['id'],5)
        for cases in ([],[r,r]):
            with self.assertRaises(q.ServiceError):q.match_fixture(g,2026,cases)
        with self.assertRaises(q.ServiceError):q.match_fixture(dict(g,visita='Arsenal'),2026,[r])

    def test_stale_prices_unavailable(self):
        g=dict(liga='Premier League',local='Chelsea',visita='Arsenal',fecha='2026-12-21')
        fx=dict(id=100,status=dict(short='NS'),timestamp=int(time.time())+900,date='2026-12-21T20:00:00Z')
        r=dict(fixture=fx,league=dict(id=39,season=2026),teams=dict(home=dict(name='Chelsea'),away=dict(name='Arsenal')))
        entries=[{'name':'A','sites':[{'zones':[],'url':'https://example.org'}]}]
        q._CACHE.clear()
        with patch.dict(os.environ,{'API_FOOTBALL_KEY':'dummy-test'}),patch.object(q,'request',side_effect=[[r],[dict(r,update='2001-01-01T00:00:00Z')]]):
            self.assertEqual(q.lookup(g,2026,entries,'',[])['status'],'stale')
        q._CACHE.clear()

    @unittest.skipUnless(os.name=='nt','Windows')
    def test_protected_round_trip(self):
        val=b"test-only"
        self.assertEqual(q.protect(q.protect(val,True),False),val)


class TestDuelo(unittest.TestCase):
    def test_before_kickoff(self):
        def fixture(day,r,a,b):
            return dict(liga='L',fecha='2026-09-'+day,local='A',visita='B',jornada=r,sinPrevia=r==1,
                        real=[[a,10,4,3],[b,8,2,4]])
        pool=[fixture('01',1,2,0),fixture('05',2,0,3),fixture('07',2,1,1)]
        result=list(train(pool,'2026-09-04'))
        pool[1]['real'][0][0]=6
        after=list(train(pool,'2026-09-04'))
        self.assertEqual(result[1][3],1)
        for x,y in zip(result,after):np.testing.assert_allclose(x[1],y[1])
