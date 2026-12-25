"""Pruebas de la fase 1. Ninguna repite la puntuación histórica."""
import csv
import hashlib
import unittest
import numpy as np
import desarrollo as d
import metricas as met
import evaluar as ev


def archived_digest(path, historical=False):
    # Git puede convertir CRLF y LF al descargar. Solo tolerar esa transformación
    # al verificar la copia de revisión. Los cálculos exigen bytes idénticos.
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    if historical:
        raw = raw.replace(b'\n', b'\r\n')
    return hashlib.sha256(raw).hexdigest()


class Desarrollo(unittest.TestCase):
    def test_equivalencia_vectorial(self):
        rng = np.random.default_rng(777)
        for rho in (-0.15, -0.07, 0, 0.05):
            cases = []
            for h, a in rng.uniform(0.4, 2.8, size=(20, 2)):
                z = d.m.matriz(h, a, rho)
                p = (z*d.m.MASKS).sum((1, 2))
                cases.append(1/np.r_[p, 1-p[3]])
            cases.append([2.6, 3.5, 2.5, 1.7, 2.3])
            rates, matrices, errors = d.fit(cases, rho)
            for i, odds in enumerate(cases):
                mu, mat, err = d.m.ajustar(odds[:3], odds[3:], rho)
                np.testing.assert_allclose(rates[i], mu, atol=1e-7, rtol=0)
                np.testing.assert_allclose(matrices[i], mat, atol=1e-7, rtol=0)
                self.assertAlmostEqual(errors[i], err, places=7)

    def test_rejilla_y_bloqueo(self):
        f = d.read(d.LOCK)
        self.assertEqual([v['rho'] for v in f['curva']], [i/100 for i in range(-15, 6)])
        self.assertEqual(f['rho'], min(f['curva'], key=lambda x: x['log_loss'])['rho'])
        self.assertEqual(f['temporadas'], ['2023/24', '2024/25'])
        self.assertEqual(f['n'], np.sum(f['frecuencias']))
        for name, digest in f['sha256'].items():
            self.assertEqual(archived_digest(d.M1/name, name in ("cobertura.py", "mercado.py")), digest)
        with self.assertRaises(ValueError):
            d.train()

    def test_rechazar_incompletos(self):
        for vals in ([2]*4, [2, 3, 4, 1, 3], [3, 3, 3, None, 2]):
            with self.assertRaises(ValueError):
                d.fit([vals], 0)


class Metricas(unittest.TestCase):
    def test_orden_signo_y_rps(self):
        z = np.array([[.1, .2], [.45, .25]])
        pred = met.from_matrix(z)
        np.testing.assert_allclose(pred[0], [.45, .35, .2])
        info = met.describe(pred, (0, 1))
        got = met.score(info, (0, 1))
        np.testing.assert_allclose(got, [-np.log(.2), 0, 1, 0, -np.log(.2),
                                        (.45**2+.8**2)/2, .35, 0, .35])

    def test_empate_y_frecuencia_cero(self):
        pred = met.from_matrix(np.array([[.5, 0], [.25, .25]]))
        a = met.score(met.describe(pred, (1, 1)), (1, 1))
        self.assertEqual(a[1:4], [0, 1, 1])
        self.assertEqual(a[7:], [1, -.25])
        b = met.score(met.describe(pred, (0, 1)), (0, 1))
        self.assertEqual(b[0], -np.log(1e-15))
        self.assertEqual(b[2], 0)

    def test_fechas_pareadas(self):
        same = met.intervals(['a', 'a', 'a'], np.array([[1.], [0.], [0.]]))
        np.testing.assert_allclose(same, [[1/3]*3])
        dates = ['a', 'a', 'b']
        vals = np.array([[1., 0], [0., 0], [0., 0]])
        ci = met.intervals(dates, vals)
        np.testing.assert_allclose(ci, [[1/3, 0, .5], [0, 0, 0]])
        np.testing.assert_array_equal(ci, met.intervals(dates, vals))

    def test_filtro_estricto(self):
        def test(upper, hits):
            return met.passes(dict(diferencias={'B': {'ll_marcador': [-1, -2, upper]}},
                                   metodos={'M1': dict(aciertos=[1, hits]), 'B': dict(aciertos=[1, 4])}))
        self.assertTrue(test(-.01, 4))
        self.assertFalse(test(0., 5))
        self.assertFalse(test(-.01, 3))


class Auditoria(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = d.read(ev.REPORT)
        with ev.TRACE.open(encoding='utf8') as f:
            cls.rows = list(csv.DictReader(f))

    def test_orden_y_solo_una_evaluacion(self):
        f = d.read(d.LOCK)
        self.assertLess(f['congelado'], self.report['inicio'])
        self.assertEqual(self.report['sha256_partidos'], archived_digest(ev.TRACE))
        for name, digest in self.report['sha256_fase1'].items():
            self.assertEqual(archived_digest(d.OUT/name), digest)
        with self.assertRaises(ValueError):
            ev.run()

    def test_probabilidades_fechas_y_cobertura(self):
        self.assertEqual(len({d.key(r) for r in self.rows}), len(self.rows))
        self.assertEqual(sum(bool(r['V2_p_x']) for r in self.rows), 1320)
        self.assertEqual(sum(bool(r['M1_p_x']) for r in self.rows), 10313)
        for r in self.rows:
            if r['ultimo_dato_referencia']:
                self.assertLess(r['ultimo_dato_referencia'], r['fecha'])
            if r['V2_p_x']:
                self.assertGreaterEqual(int(r['jornada']), 2)
                self.assertLessEqual(r['fecha'], '2026-12-22')
            for name in ev.MODELS:
                if not r[name+'_p_x']:
                    continue
                p = [float(r[name+'_p_'+sign]) for sign in ('1','x','2')]
                self.assertAlmostEqual(sum(p), 1, places=11)
                self.assertTrue(min(p) >= 0)
                self.assertTrue(0 <= float(r[name+'_p_resultado']) <= 1)
                q = [float(r[name+'_p_marcador_'+str(i)]) for i in (1, 2, 3)]
                self.assertTrue(1 >= q[0] >= q[1] >= q[2] >= 0)
            if r['residuo']:
                self.assertEqual(int(r['residuo_alto']), int(float(r['residuo']) > .03))

    def test_mismos_partidos_y_sensibilidad(self):
        self.assertEqual(len(self.report['residuo_alto']),
                         sum(r['residuo_alto'] == '1' for r in self.rows))
        for sample in ('historico', 'secundario'):
            rows = [r for r in self.rows if r['muestra'] == sample]
            for table in ('principal', 'sensibilidad'):
                t = self.report[sample][table]
                n = sum(1 for r in rows if table == 'principal' or r['residuo_alto'] == '0')
                self.assertEqual(n, t['total']['n'])
                self.assertEqual(n, sum(a['n'] for a in t['ligas'].values()))
                for name, stats in t['total']['metodos'].items():
                    self.assertTrue(all(r[name+'_p_1'] for r in rows))
                    self.assertEqual(n, sum(a['n'] for a in stats['tramos']))
                    if name != 'M1':
                        for key in met.MEASURES:
                            self.assertAlmostEqual(t['total']['metodos']['M1'][key][0]-stats[key][0],
                                                   t['total']['diferencias'][name][key][0], places=11)
