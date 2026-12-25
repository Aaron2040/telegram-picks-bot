"""Controles sin red ni escrituras en las emisiones del proyecto."""
import csv
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import capturar as cap
import fuente
import informe as rep
import lectura as src
from lectura import r, np


def instant(hms):
    return '2026-12-26T'+hms+'Z'


def base():
    return dict(id='prueba', partido=[src.PL, '2026-12-26', 17, 'A', 'B'],
                inicio=instant('12:30:00'), emitido=instant('09:00:15'),
                V2_cal=dict(emitido=instant('09:00:17')))


def item(t):
    g = base()
    return dict(partido=g['partido'], inicio=g['inicio'], captura=instant(t),
                emitido=instant(t), M1=True)


class Mercados(unittest.TestCase):
    def test_mediana_tras_quitar_margen(self):
        odds = {'A':[2, 3, 4], 'B':[4, 3, 2], 'C':[4, 2, 3]}
        expected = np.array([3.,4.,4.])/11
        np.testing.assert_allclose(src.probability(odds), expected)
        p = src.model(odds, {'A':[2,2], 'C':[1.8,2.1]})
        self.assertEqual(p['rho'], -.07)
        self.assertAlmostEqual(sum(p['probabilidad']), 1)
        self.assertAlmostEqual(np.sum(p['matriz']), 1)
        self.assertEqual(len(p['marcadores']), 3)

    def test_falta_mercado_o_segunda_casa(self):
        for one, ou in [({}, {}), ({'a':[2,3,4]}, {'b':[2,2],'c':[2,2]}),
                        ({'a':[2,3,4],'b':[3,3,3]}, {'a':[2,2]})]:
            self.assertIsNone(src.model(one, ou))

    def test_no_contar_dos_veces_o_usar_apertura(self):
        def row(b, pick, val, line='2.5', scope='full_time'):
            return dict(bookmaker=b, selection=pick, odds=val, line=line, odds_open='2',
                        scope=scope, market='over_under')
        rows = [row('Casa', 'over','1.8'), row(' CASA ', 'under','2'),
                row('B','over',''), row('B','under','2'), row('B','over','2','3.5'),
                row('B','over','2','2.5','first_half')]
        self.assertEqual(src.groups(rows)[1], {'casa':[1.8, 2.]})
        rows.append(row('casa','over','2.2'))
        self.assertEqual(src.groups(rows)[1], {})

    def test_indices_no_inventan_marcador(self):
        rows = [dict(bookmaker='A', selection='', selection_index='1',
                     odds='5', scope='full_time', market='correct_score')]
        one, ou, exact = src.groups(rows)
        self.assertEqual(exact, [dict(casa='a', indice='1', etiqueta='', cuota=5.)])
        self.assertIsNone(src.model(one, ou))

    def test_fd_ignora_cierres_y_agregados(self):
        row = {name+s:'2' for name in ('B365C','Avg','Max','PSC') for s in ['H','D','A','>2.5','<2.5']}
        self.assertEqual(src.fd_groups(row), ({},{},[]))
        for k in ('B365','PS','P'):
            row.update({k+s:'2' for s in ['H','D','A','>2.5','<2.5']})
        one, ou, _ = src.fd_groups(row)
        self.assertEqual((len(one),len(ou)), (2,2))

    def test_fd_manual_solo_cruce_exacto(self):
        k = ('LaLiga', '2026-12-26', 17, 'AAA', 'BBB')
        cols = ['Div', 'Date', 'Time', 'HomeTeam', 'AwayTeam']
        raw = (','.join(cols)+'\nSP1,26/12/2026,12:30,AAA,BBB\n').encode()
        def run(data):
            return list(src.other({'fixtures.csv':data}, {k:instant('12:30:00')},
                                  r.parse(instant('09:40:00'))))
        self.assertEqual(run(raw)[0][0], k)
        self.assertFalse(run(raw.replace(b'12:30', b'12:31')))
        self.assertFalse(run(raw.replace(b'BBB', b'CCC')))
        self.assertFalse(run(raw.replace(b'SP1', b'E0')))


class Ventanas(unittest.TestCase):
    def test_hasta_el_instantaneo_de_v2(self):
        for stamp, expected in [('09:00:14','principal'), ('09:00:15','principal'),
                                ('09:00:16','desfasada'), ('08:59:59','desfasada')]:
            self.assertEqual(rep.classify(item(stamp),base()), (expected,))
        t = item('09:00:14')
        t['emitido'] = instant('09:00:16')
        self.assertEqual(rep.classify(t,base()), ('desfasada',))

    def test_primera_previa_y_ultima_cercana(self):
        data = [item(t) for t in ('12:29:59','09:00:01','12:00:00','09:00:05','11:59:59')]
        chosen = rep.select(data, base())
        self.assertEqual(chosen['principal'], data[1])
        self.assertEqual(chosen['desfasada'], data[-1])
        self.assertEqual(chosen['cercana'], data[0])
        self.assertIn('cercana', rep.classify(data[2],base()))
        self.assertNotIn('cercana', rep.classify(data[-1],base()))

    def test_inicio_aplazamiento_y_conflicto(self):
        self.assertFalse(rep.classify(item('12:30:00'), base()))
        self.assertFalse(rep.classify(item('12:30:01'), base()))
        self.assertFalse(rep.classify(item('09:00:00'), dict(base(),inicio=instant('13:00:00'))))
        self.assertFalse(rep.classify(item('09:00:00'), dict(base(),partido=['otra clave'])))
        self.assertFalse(rep.select([dict(item('09:00:01'),M1=None)],base()))

    def test_publicacion_atomica(self):
        with tempfile.TemporaryDirectory() as td:
            folder, meta = Path(td), dict(lote='test')
            a = [item('11:00:00')]
            clock = lambda:r.parse(instant('11:00:01'))
            cap.store(folder, meta, a, clock)
            previous = (folder/'test.json').read_bytes()
            with self.assertRaises(FileExistsError):
                cap.store(folder,meta,[item('11:00:01')],clock)
            self.assertEqual(previous,(folder/'test.json').read_bytes())
            with self.assertRaises(ValueError):
                cap.store(folder,dict(lote='otro'),a,lambda:r.parse(base()['inicio']))
            self.assertFalse((folder/'otro.json').exists())

    def test_limite_retadores(self):
        with patch.object(cap.protocolo,'state',return_value={'A':'retador','B':'retador'}):
            with self.assertRaises(ValueError):
                cap.slots()

    def test_separacion_de_decisiones(self):
        self.assertEqual(rep.summary([],True)['estado'],'pendiente')
        self.assertIsNone(rep.summary([],True)['ic95'])
        self.assertEqual(rep.summary([],False)['estado'],'descriptivo')
        pairs = [({}, {}, dict(id=str(i),fecha=str(i%4),dif=-.02,top=0)) for i in range(300)]
        self.assertEqual(rep.summary(pairs[:-1],True)['estado'],'pendiente')
        self.assertEqual(rep.summary(pairs,True)['estado'],'apto para revisión')
        self.assertEqual(rep.summary(pairs,False)['estado'],'descriptivo')

    def test_pareja_con_resultado(self):
        p = src.model({'A':[2, 3, 4], 'B':[4, 3, 2]}, {'A':[2,2], 'B':[2,2]})
        b = base()
        z = rep.capas.poisson([1.4, 1.1])
        b['V2'] = dict(estimacion=[[1.4],[1.1]], marcadores=[dict(local=i,visita=j)
                      for i,j in rep.capas.leading(z,3)])
        b['V2_cal']['probabilidad'] = [.4,.3,.3]
        a,v,t = rep.paired(b, {'M1':p}, [2,1])
        self.assertAlmostEqual(t['dif'], a['ll_1x2']-v['ll_1x2'])
        self.assertEqual(t['top'],a['top3']-v['top3'])


class Entrega(unittest.TestCase):
    def test_sin_datos_brutos_y_desfase_real(self):
        summary = json.loads((src.HERE/'resumen.json').read_bytes())
        data = src.HERE/'partidos.csv'
        self.assertEqual(fuente.sha(data.read_bytes().replace(b'\r\n',b'\n')),summary['sha256_partidos'])
        with data.open(encoding='utf8') as file:
            rows = list(csv.DictReader(file))
        self.assertFalse({'cuota','odds','odds_open','bookmaker','precios'} & set(rows[0]))
        self.assertEqual(len(rows),120)
        actual = [x for x in rows if x['grupo']=='desfasada']
        self.assertEqual(len(actual),20)
        self.assertEqual(sum(int(x['ofertas_exacto']) for x in actual),14770)
        for x in actual:
            self.assertEqual(x['fuente'],fuente.OM)
            self.assertTrue(r.parse(x['v2_utc']) < r.parse(x['captura_utc']) <=
                            r.parse(x['m1_utc']) < r.parse(x['inicio_utc']))
            self.assertGreaterEqual(min(int(x['casas_1x2']),int(x['casas_25'])),2)
            self.assertAlmostEqual(sum(float(x['M1_p_'+k]) for k in ['1','x','2']),1)
