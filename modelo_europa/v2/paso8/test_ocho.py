"""Pruebas sin red sobre el corte de diciembre y los informes de disponibilidad."""
import sys,unittest,csv,json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parents[2]))
from novedades import allowed,identity,SNAP,OUT,read,FREEZE
from tools import admin_lab as lab
from tools import lab_v2

class TestRegistro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel=read(OUT/'panel.json')
    def test_limite_fechas(self):
        for g in self.panel['juegos'].values():
            for side in g['equipos']:
                for k in ('ultima','parte','parteNombres'):
                    if side.get(k):
                        self.assertLess(side[k],g['fecha'])
                        self.assertLessEqual(side[k],FREEZE)
                for x in side['ausentes']:
                    self.assertLess(x['fecha'],g['fecha'])
                    self.assertNotIn(x['jugador'],side['titulares'])
                    if x['relevo']:self.assertIn(x['relevo'],side['titulares'])
    def test_jornada_del_parte(self):
        m=SimpleNamespace(league='Premier League',day='2026-10-15',week=8)
        def check(day,n):
            v={'ENG':[(day,n,'https://example.org',{'test':[]},{})]}
            return allowed(m,'test',v)
        self.assertFalse(check('2026-10-15',8))
        self.assertFalse(check('2026-10-11',9))
        self.assertFalse(check('2026-10-01',8))
        self.assertTrue(check('2026-10-11',8))
    def test_homonimos(self):
        names={'1':{'name':'Juan Rodríguez'},'2':{'name':'Víctor Rodríguez'}}
        self.assertIsNone(identity(['Rodriguez'],names))
        self.assertEqual(identity(['Victor Rodriguez'],names),'2')
    def test_seleccion(self):
        cv=read(OUT/'seleccion.json')
        self.assertEqual(cv['configuraciones'],216)
        for r in cv['cortes']:self.assertLess(r['ultimo_dato'],r['corte'])
        self.assertEqual(cv['cortes'][-1]['ultimo_dato'],'2026-11-30')
        with (OUT/'partidos.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f,delimiter=';'))
        self.assertEqual(len(rows),1320)
        for key in ('Híbrido J2','V2'):
            hits=sum(r['final'] in r[key].split(' / ') for r in rows)
            self.assertEqual(hits,self.panel['comparacion']['Desde J2']['modelos'][key][1])
    def test_extras(self):
        counts=self.panel['extrasCoverage']
        self.assertEqual(counts['posesion']['reales'],1410)
        self.assertEqual(counts['bandas']['recientes'],92)
        self.assertEqual(counts['bandas']['proximos'],120)
        for row in self.panel['extras'].values():
            for which in ('real','previsto'):
                p=row['posesion'][which]
                if p:self.assertAlmostEqual(sum(p),100,places=1)
            if row['bandas']['previsto']:self.assertGreaterEqual(row['bandas']['muestra'],24)
            if row['fecha']>FREEZE:
                for k in ['bandas','posesion']:self.assertIsNone(row[k]['real'])
    def test_villa_fulham(self):
        panel=self.panel
        self.assertEqual(panel['extrasCoverage']['bandas']['reales'],144)
        for team in ('Aston Villa','Fulham'):
            rounds=sorted(r['jornada'] for r in panel['extras'].values()
                          if team in (r['local'],r['visita']) and r['bandas']['real'])
            self.assertEqual(rounds,list(range(1,17)))
        key='s40481696091'
        self.assertEqual(panel['extras'][key]['bandas']['real'],[15,9])
        teams=panel['juegos'][key]['equipos']
        self.assertIn('Amadou Onana',[x['jugador'] for x in teams[0]['soloParte']])
        self.assertIn('Ryan Sessegnon',[x['jugador'] for x in teams[1]['ausentes']])
        for g in panel['juegos'].values():
            for side in g['equipos']:
                for row in side.get('soloParte',[]):
                    self.assertLess(row['fecha'],g['fecha'])
                    self.assertNotIn(row['jugador'],side['titulares'])
                    self.assertTrue(row['fuente'].startswith('https://'))

    def test_privado(self):
        for who in ({'id':9},{'id':8,'is_bot':True},{}):
            with self.assertRaises(ValueError):lab.payload('/modelo/datos',who,8)
        with patch.object(lab,'auto_update',False),patch.object(lab,'snapshot',return_value=SNAP):
            data=lab.payload('/modelo/datos',{'id':8},8)
            self.assertEqual(data['v2Info']['partidos'],1440)
            self.assertEqual(data['v2Info']['extraStats']['Desde J2']['bandas']['n'],119)
            for g in data['games']:
                self.assertTrue(g.get('v2') and g.get('hibrido'))
                self.assertIsNotNone(g['posesion']['previsto'])
                self.assertIsNotNone(g['bandas']['previsto'])
                if g['real']:self.assertIsNotNone(g['bandas']['real'])
            first=data['games'][0]['v2']
            for score in first['marcadores']:
                event=lab.payload('/modelo/escena/'+first['key']+'/'+str(score['escenario']),{'id':8},8)
                self.assertEqual([s[0] for s in event['counts']],[score['local'],score['visita']])

if __name__=='__main__': unittest.main()
