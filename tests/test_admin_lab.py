import hashlib
import hmac
import json
import threading
import time
import unittest
from xml.etree import ElementTree
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from tools import live_preview as server, admin_lab

def token(uid, age=0):
    fields = dict(auth_date=str(int(time.time())-age),user=json.dumps({"id":uid}))
    msg = "\n".join(f"{k}={v}" for k,v in sorted(fields.items()))
    fields["hash"] = hmac.new(b"demo-only",msg.encode(),hashlib.sha256).hexdigest()
    return urlencode(fields).encode()

class TestLab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv=server.ThreadingHTTPServer(("127.0.0.1",0),server.Preview)
        cls.base="http://127.0.0.1:"+str(cls.srv.server_port)
        cls.thread=threading.Thread(target=cls.srv.serve_forever,daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join()
    def setUp(self):
        for p in (patch.object(server,'SECRET',b'demo-only'),
                  patch.object(server,'TEST_ACCOUNT',0),
                  patch.dict(server.ENV,{'ADMIN_CHAT_ID':'71'})):
            p.start()
            self.addCleanup(p.stop)
    def test_separate_shell(self):
        with urlopen(self.base+'/?tgWebAppStartParam=modelo') as r:
            html=r.read()
        self.assertIn(b'/modelo/app.js',html)
        self.assertNotIn(b'probabilidad":',html)
        with urlopen(self.base+'/?tgWebAppStartParam=home') as r:
            self.assertIn(b'wallet.js',r.read())
        with self.assertRaises(HTTPError) as exc:
            urlopen(self.base+'/modelo/datos')
        self.assertEqual(exc.exception.code,404)
    def test_league_globe(self):
        with urlopen(self.base+'/?tgWebAppStartParam=modelo') as r:
            html = r.read()
        self.assertIn(b'/modelo/globe.js', html)
        self.assertIn(b'id="countrySearch"', html)
        with urlopen(self.base+'/modelo/globe.js') as r:
            self.assertEqual(r.headers.get_content_type(), 'application/javascript')
            self.assertIn(b'/modelo/atlas.png', r.read())
        with urlopen(self.base+'/modelo/flags.js') as r:
            self.assertEqual(r.headers.get_content_type(), 'application/javascript')
            images = json.loads(r.read().decode().split('export default ')[1].strip().rstrip(';'))
            self.assertEqual(set(images), set("ENG ESP ITA GER FRA NED POR BEL TUR DEN".split()))
            self.assertTrue(all(data.startswith('data:image/png;base64,iVBOR') for data in images.values()))
        with urlopen(self.base+'/modelo/atlas.png') as r:
            self.assertEqual(r.headers.get_content_type(), 'image/png')
            self.assertEqual(r.read(8),b'\x89PNG\r\n\x1a\n')

    def test_current_league_assets(self):
        logos = ("ENG-26.svg", "ESP.png", "ITA-26.png", "GER-26.svg", "FRA.webp",
                 "NED-26.svg", "POR-26.png", "BEL-26.png", "TUR-26.png", "DEN.webp",
                 "UCL-26.png", "UEL-26.png", "UECL-26.svg", "FRI-26.png")
        formats = {"png": ("image/png", b"\x89PNG"), "webp": ("image/webp", b"RIFF"),
                   "svg": ("image/svg+xml", b"<svg")}
        for logo in logos:
            with self.subTest(logo=logo), urlopen(self.base+'/modelo/leagues/'+logo) as r:
                mime, header = formats[logo.split('.')[-1]]
                self.assertEqual(r.headers.get_content_type(), mime)
                content=r.read()
                if logo.endswith('.svg'):
                    # La declaración XML es opcional. Verificar la raíz SVG real.
                    self.assertEqual(ElementTree.fromstring(content).tag,'{http://www.w3.org/2000/svg}svg')
                else:
                    self.assertTrue(content.lstrip().startswith(header))

    def test_crest_assets(self):
        with urlopen(self.base+'/modelo/clubes.js') as r:
            self.assertIn(b'FC Barcelona',r.read())
        for name in ('83.png','1068.png','364-dark.png'):
            with urlopen(self.base+'/modelo/crests/'+name) as r:
                self.assertEqual(r.headers.get_content_type(),'image/png')
                self.assertEqual(r.read(8),b'\x89PNG\r\n\x1a\n')
        with self.assertRaises(HTTPError) as exc:
            urlopen(self.base+'/modelo/crests/unknown.png')
        self.assertEqual(exc.exception.code,404)

    def test_no_access_to_others(self):
        for body in [b'', token(71,4000),token(72),token(71)+b'x']:
            for path in ('datos','escena/g0/1','jugadores/2517036'):
                with self.assertRaises(HTTPError) as exc:
                    urlopen(self.base+'/modelo/'+path,body)
                self.assertEqual(exc.exception.code,403)
    def test_exact_score_consistency(self):
        import numpy as np
        from modelo_europa.entrenar import simulate
        pred=np.array([[1.46,12.,4.,6.,10.,2.,.1],[1.12,10.,4.,4.,14.,3.,.1]])
        for n in (10000,100000):
            np.testing.assert_array_equal(simulate(pred,822,n,goals_only=True)[:,:,0],
                                          simulate(pred,822,n)[:,:,0])

    def test_models(self):
        with urlopen(self.base+'/modelo/datos',token(71)) as r:
            self.assertIn("no-store",r.headers["Cache-Control"])
            games=json.load(r)["games"]
        self.assertTrue(games)
        self.assertTrue(any(g["real"] is not None for g in games))
        self.assertEqual(len(games),len(set(g["key"] for g in games)))
        season=admin_lab.snapshot().stem.split("_")[-1]
        year=2000+int(season[:2])
        for game in games:
            self.assertLess(game['ajuste'],game['fecha'])
            self.assertLess(game['hasta'],game['fecha'])
            self.assertGreaterEqual(game['hasta'],str(year)+'-07-01')
            self.assertLess(game['fecha'],str(year+1)+'-07-01')
            self.assertAlmostEqual(sum(game['probabilidad']),1)
            self.assertNotIn('players',game)
            top=game['marcadores']
            self.assertEqual(len(top),3)
            self.assertEqual(len({(s['local'],s['visita']) for s in top}),3)
            self.assertGreaterEqual(top[0]['veces'],top[1]['veces'])
            self.assertGreaterEqual(top[1]['veces'],top[2]['veces'])
            self.assertLessEqual(sum(s['veces'] for s in top),admin_lab.N_SIM)
            for s in top:
                self.assertGreater(s['veces'],0)
                route='/modelo/escena/'+game['key']+'/'+str(s['escenario'])
                self.assertEqual([v[0] for v in admin_lab.payload(route,{'id':71},71)['counts']],
                                 [s['local'],s['visita']])
            for n in (1,admin_lab.N_SIM):
                p=admin_lab.payload('/modelo/escena/'+game['key']+'/'+str(n),{'id':71},71)
                for team in p['counts']:
                    if game['full']:
                        self.assertTrue(team[0]<=team[2]<=team[1])
                        self.assertEqual(len(team),10)
                        self.assertLessEqual(team[8],team[1]-team[2])
                    else:
                        self.assertEqual(len(team),1)
            self.assertEqual(p["counts"][0][9],p["counts"][1][2]-p["counts"][1][0])
            base=game["base"]
            s=base['marcadores'][0]
            p=admin_lab.payload('/modelo/escena/'+base['key']+'/'+str(s['escenario']),{'id':71},71)
            self.assertEqual([v[0] for v in p['counts']],[s['local'],s['visita']])
            if game["full"]:
                self.assertIsInstance(admin_lab.payload('/modelo/jugadores/'+game['key'],{'id':71},71)['players'],list)
        with self.assertRaises(ValueError):
            admin_lab.payload('/modelo/escena/'+games[0]['base']['key']+'/10001',{'id':71},71)
        for n in ('0','100001','a'):
            with self.assertRaises(ValueError):
                admin_lab.payload('/modelo/escena/'+games[0]['key']+'/'+n,{'id':71},71)
