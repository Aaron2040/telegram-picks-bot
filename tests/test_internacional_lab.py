"""Pruebas locales, sin conectar con Telegram ni consultar proveedores."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from tools import admin_lab
from modelo_europa.internacional.motor import simulate,train_friendlies

class TestInternacional(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=Path(__file__).resolve().parents[1]/'modelo_europa/internacional'
        cls.panel=json.loads((cls.base/'salida/panel.json').read_text(encoding='utf8'))

    def test_privado(self):
        with patch.object(admin_lab,'snapshot',side_effect=AssertionError('No debe cargar el panel de créditos')):
            for user in ({},{'id':9},{'id':12,'is_bot':True}):
                with self.assertRaises(ValueError):admin_lab.payload('/modelo/competiciones',user,12)
            self.assertEqual(self.panel,admin_lab.payload('/modelo/competiciones',{'id':12},12))
        self.assertIn('/modelo/torneos.js',admin_lab.ASSETS)
        self.assertNotIn('/modelo/competiciones',admin_lab.ASSETS)
        self.assertNotIn('/modelo/panel.json',admin_lab.ASSETS)

    def test_clasificaciones(self):
        self.assertEqual(len(self.panel['ligas']),10)
        for k,v in {**self.panel['ligas'],**self.panel['copas']}.items():
            if k=='amistosos':
                self.assertNotIn('tabla',v)
                continue
            tabla=v['tabla']
            self.assertEqual(sum(t['gf'] for t in tabla),sum(t['gc'] for t in tabla))
            self.assertEqual(sum(t['g'] for t in tabla),sum(t['p'] for t in tabla))
            self.assertEqual([t['pos'] for t in tabla],list(range(1,len(tabla)+1)))
            if not v['prevista']:
                self.assertTrue(all(t['pj']==v['jornadas'] for t in tabla));continue
            rows=v['prevista']
            self.assertEqual({r['id'] for r in tabla},{r['id'] for r in rows})
            self.assertAlmostEqual(sum(r['primero'] for r in rows),1)
            self.assertAlmostEqual(sum(r['puesto'] for r in rows),len(tabla)*(len(tabla)+1)/2)
            if len(rows)==36:
                self.assertAlmostEqual(sum(r['ocho'] for r in rows),8)
                self.assertAlmostEqual(sum(r['veinticuatro'] for r in rows),24)
            for row in rows:
                r=tabla[row['actual']-1]
                self.assertEqual(r['id'],row['id'])
                self.assertTrue(r['pts']<=row['pts']<=r['pts']+3*(v['jornadas']-r['pj']))
                self.assertEqual(row['pj'],v['jornadas'])
            if k=='Superliga':self.assertEqual(v['jornadas'],32)

    def test_partidos_y_mapa(self):
        ids=set()
        for key,v in self.panel['copas'].items():
            for g in v['partidos']:
                self.assertNotIn(g['id'],ids)
                ids.add(g['id'])
                self.assertLessEqual(g['previa']['corte'],g['fecha'])
                self.assertAlmostEqual(sum(g['previa']['probabilidad']),1)
                for c in g['paises']:self.assertIn(key,self.panel['paises'][c]['torneos'])
                if key!='amistosos':
                    self.assertTrue(set(g['ids']).issubset({t['id'] for t in v['tabla']}))
                self.assertEqual(len(g['previa']['marcadores']),5)
        self.assertEqual(len(self.panel['paises']['ESP']['torneos']),4)

    def test_amistoso_no_entrena_su_resultado(self):
        gs=[dict(fecha=d,liga='amistosos',ids=['a','b'],goles=[1,2]) for d in
            ('2025-09-20','2026-01-10','2026-01-10','2026-03-20')]
        def before():
            items,_=train_friendlies(gs,'2026-01-01','2026-04-01')
            return [g['previa'] for g in items]
        x=before()
        gs[1]['goles']=[6,0]
        y=before()
        self.assertEqual(x[:2],y[:2])
        self.assertNotEqual(x[-1],y[-1])

    def test_puntos_publicados_y_reproducibilidad(self):
        tabla=[dict(id=str(i),equipo=str(i),pos=i+1,pj=1,pts=4*(1-i),gf=1,dg=0) for i in range(2)]
        def predict():return simulate(tabla,[('1','0',np.array([1.,1.]))],2,431,samples=200)
        a=predict()
        self.assertEqual(a,predict())
        self.assertEqual(a[0]['primero'],1)
        with self.assertRaises(ValueError):simulate(tabla,[],2,431)
