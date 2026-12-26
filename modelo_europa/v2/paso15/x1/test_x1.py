"""Comprobaciones de la auditoría de cobertura, sin ejecutar modelos."""
import csv
import json
import unittest
from datetime import date, timedelta
from unittest.mock import patch

if __package__:
    from . import inventario as inv
else:
    import inventario as inv

src = inv.src


def game(lag=0, h='A', a='B', week=8, league='ENG', fields=('goles',), xi=False):
    day = date(2026, 12, 10)-timedelta(days=lag)
    return dict(key=(league,day.isoformat(),h,a), week=week, year=day.year,
                fields=set(fields), xi=xi, ref=False, reports=False, names=False)


class Temporal(unittest.TestCase):
    def test_futuro_mismo_dia_y_adelantos(self):
        before = [game(3,week=9),game(2,week=8),game(),game(-1)]
        self.assertEqual(inv.previous(game(),before), [])

    def test_orden(self):
        with self.assertRaises(ValueError):
            inv.scan([game(),game(4)])

    def test_duelos_en_ambos_sentidos(self):
        for lag, known in [(365,True),(366,False)]:
            g = game()
            inv.scan([game(lag,'B','A',1), g])
            self.assertEqual('duelos' in g['factor'],known)

    def test_sede_y_otra_liga(self):
        g = game()
        prior = [game(i,week=1) for i in (4,3,2)]
        prior[0]['key'] = ('ESP', *prior[0]['key'][1:])
        inv.scan([*prior,g])
        self.assertNotIn('sede',g['factor'])
        inv.scan([*prior, game(1,week=2),g])
        self.assertIn('sede',g['factor'])

    def test_tres_de_cinco_por_equipo(self):
        g = game()
        full = ('remates','posesion','arco')
        rows = [game(i,week=1,fields=full if i>=4 else ()) for i in range(6,0,-1)]
        inv.scan(rows+[g])
        self.assertNotIn('estilo',g['factor'])
        rows[-1]['fields'].add('remates')
        inv.scan(rows+[g])
        self.assertIn('remates',g['factor'])
        self.assertNotIn('estilo',g['factor'])
        rows[-1]['fields'].update(full)
        inv.scan(rows+[g])
        self.assertIn('estilo',g['factor'])

    def test_dos_clubes_y_descanso(self):
        for lag in (60,61):
            g = game()
            inv.scan([game(lag,'A','C',3,xi=True),g])
            self.assertNotIn('descanso',g['factor'])
            inv.scan([game(lag,week=3,xi=True),g])
            self.assertEqual('descanso' in g['factor'],lag==60)
            self.assertIn('once_previo',g['factor'])

    def test_acta_final_aislada(self):
        g = game(xi=True)
        g['ref'] = True
        inv.scan([g])
        self.assertEqual(g['acta'],{'acta_xi','acta_ref'})
        self.assertEqual(g['factor'],set())
        self.assertEqual(g['objetivo'],{'signo','goles','marcador'})


class Datos(unittest.TestCase):
    def test_cero_y_ausencia(self):
        self.assertTrue(src.countable([0,0]))
        for v in (None,'',False,-1,float('nan'),1.2):
            self.assertFalse(src.countable([1,v]))
        self.assertTrue(src.fraction('55','45'))
        self.assertFalse(src.fraction('55',''))

    def test_proyeccion(self):
        with patch.object(src,'blob',return_value=b'a,b,c\n1,2,3\n'):
            self.assertEqual(list(src.columns(None,['a','c'])),[{'a':'1','c':'3'}])
        with patch.object(src,'blob',return_value=b'a,a\n1,2\n'):
            with self.assertRaises(ValueError):
                list(src.columns(None,['a']))

    def test_umbrales_y_tamano(self):
        def counts(n,k):
            return {'n':n,'factor':{'arbitro':{'n':k},'sede':{'n':k}}}
        data = {'total':counts(200,160),'ligas':{'X':counts(99,99),'Y':counts(150,105)}}
        self.assertTrue(inv.gate('factor','sede',data)['global_suficiente'])
        self.assertEqual(inv.gate('factor','sede',data)['ligas_sobre_minimo'],['Y'])
        self.assertFalse(inv.gate('factor','arbitro',data)['global_suficiente'])

    def test_sumas_y_denominadores(self):
        doc = json.loads((src.OUT/'resumen.json').read_text(encoding='utf8'))
        self.assertFalse(doc['entrenamiento'])
        for table in doc['tablas'].values():
            total, leagues = table['total'], table['ligas']
            self.assertEqual(len(leagues),10)
            self.assertEqual(total['n'],sum(a['n'] for a in leagues.values()))
            for group in ('factor','objetivo','acta'):
                for key,val in total[group].items():
                    self.assertEqual(val['n'],sum(a[group][key]['n'] for a in leagues.values()))
                    self.assertEqual(val['pct'],round(100*val['n']/total['n'],4))
                    self.assertLessEqual(val['n'],total['n'])

    @unittest.skipUnless((src.MOD/'salida/temporada_2627.json').exists() and
                         (src.DATA/'footballdata/2324/E0.csv').exists(),'requiere copia local del corte')
    def test_reproduccion_local(self):
        doc, rows = inv.run()
        saved = json.loads((src.OUT/'resumen.json').read_text(encoding='utf8'))
        for key in ('controles','tablas','fuentes_sha256','corte'):
            self.assertEqual(doc[key],saved[key],key)
        with (src.OUT/'cobertura.csv').open(encoding='utf8',newline='') as f:
            data = list(csv.reader(f))[1:]
        self.assertEqual(data, [list(map(str,row)) for row in rows])


if __name__ == '__main__':
    unittest.main()
