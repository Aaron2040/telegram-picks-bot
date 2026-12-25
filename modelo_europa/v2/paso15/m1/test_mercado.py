"""Fase 0. El ajuste se prueba exclusivamente con entradas sintéticas."""
import csv
import json
import math
import unittest

import numpy as np

if __package__:
    from . import cobertura as c, mercado as m
else:
    import cobertura as c
    import mercado as m


class Mercado(unittest.TestCase):
    def test_recuperacion_sintetica(self):
        # Referencia independiente con factoriales, sin usar MASKS ni matriz.
        def pmf(rate):
            return [math.exp(-rate) * rate**k / math.factorial(k) for k in range(13)]

        errors = []
        for h, a in ((1.4, 1.1), (0.45, 1.8), (1.2, 1.2), (2.75, 0.65), (2.2, 2.6)):
            for rho in (-0.15, 0, 0.05):
                with self.subTest(tasas=(h, a), rho=rho):
                    ref = np.outer(pmf(h), pmf(a))
                    shift = ref[1, 1] * rho
                    ref[:2, :2] += np.array([[-shift, shift], [shift, -shift]])
                    ref /= ref.sum()
                    p = np.array([np.tril(ref, -1).sum(), ref.trace(), np.triu(ref, 1).sum()])
                    under = sum(ref[i, j] for i in range(3) for j in range(3-i))
                    q = np.array([1-under, under])
                    rates, mat, residual = m.ajustar(1/(1.02*p), 1/(1.01*q), rho)
                    error = float(np.max(np.abs(rates - [h, a])))
                    self.assertLess(error, 1e-6)
                    self.assertLess(residual, 1e-6)
                    np.testing.assert_allclose(ref, mat, atol=1e-7, rtol=0)
                    errors.append(error)
        self.assertEqual(len(errors), 15)
        print(f"15 casos sintéticos. Error máximo absoluto en tasas = {max(errors):.3e}")

    def test_matriz(self):
        for h in (0, 0.2, 1.5, 3.9):
            for a in (0, 0.7, 1, 4):
                for rho in (-0.15, 0, 0.05):
                    matrix = m.matriz(h, a, rho)
                    self.assertEqual(matrix.shape, (13, 13))
                    self.assertTrue(np.isfinite(matrix).all() and (matrix >= 0).all())
                    self.assertAlmostEqual(matrix.sum(), 1, places=14)

    def test_matriz_invalida(self):
        for arg in ((-1, 1), (1, np.nan), (1, np.inf), (5, 5, 0.05)):
            with self.assertRaises(ValueError):
                m.matriz(*arg)

    def test_cuotas_invalidas_en_cualquier_posicion(self):
        for value in (None, "", "abc", np.nan, np.inf, -np.inf, 1, 0.99, 0, -1):
            for i in range(5):
                odds = [3, 3, 3, 2, 2]
                odds[i] = value
                with self.assertRaises(ValueError):
                    m.ajustar(odds[:3], odds[3:])

    def test_mercados_incompletos(self):
        for bad in (None, [], [2], [[2, 2]], [2]*4):
            with self.assertRaises(ValueError):
                m.sin_margen(bad)
        with self.assertRaises(ValueError):
            m.ajustar([3, 3], [2, 2])
        with self.assertRaises(ValueError):
            m.ajustar([3, 3, 3], [2, 2, 2])

    def test_sin_margen(self):
        np.testing.assert_allclose(m.sin_margen([2, 3, 4]), np.array([6, 4, 3])/13)


class Cobertura(unittest.TestCase):
    def test_sin_sustitucion_por_cierre(self):
        row = dict(Date="20/10/2024", Div="E0", HomeTeam="A", AwayTeam="B",
                   FTHG="1", FTAG="0", FTR="H")
        for k in c.ONE + c.TOTAL:
            row[k.replace("Avg", "AvgC")] = "2"
        self.assertEqual(c.classify(row, "E0", 2024, {})["estado"], "faltan_ambos")
        row.update(dict.fromkeys(c.ONE + c.TOTAL, "2"))
        self.assertEqual(c.classify(row, "E0", 2024, {})["estado"], "apto")
        for col in c.ONE + c.TOTAL:
            for val in ("", "1", "NaN"):
                g = c.classify({**row, col: val}, "E0", 2024, {})
                self.assertEqual(g["estado"], "falta_1x2" if col in c.ONE else "falta_ou")
                self.assertFalse(any(g[k] for k in c.FIELDS[-5:]))

    def test_entrega(self):
        with (c.OUT/"partidos.csv").open(encoding="utf8", newline="") as f:
            data = csv.DictReader(f)
            self.assertEqual(tuple(data.fieldnames), c.FIELDS)
            rows = list(data)
        summary = json.loads((c.OUT/"resumen.json").read_text(encoding="utf8"))
        self.assertEqual(len(rows), len({tuple(r[k] for k in c.FIELDS[:5]) for r in rows}))
        for r in rows:
            vals = [r[k] for k in c.FIELDS[-5:]]
            if r["estado"] == "apto":
                self.assertTrue(r["resultado"] and r["con_ou"] == r["con_1x2"] == "1")
                self.assertTrue(all(0 < float(x) < 1 for x in vals))
                for group in (vals[:3], vals[3:]):
                    self.assertAlmostEqual(sum(map(float, group)), 1, delta=1.6e-6)
            else:
                self.assertFalse(any(vals))
            for k in ("con_1x2", "con_ou"):
                r[k] = int(r[k])
        self.assertEqual(c.summarize([r for r in rows if r["temporada"] != "2026/27"]),
                         summary["historico"])
        for season, block in summary["temporadas"].items():
            group = [r for r in rows if r["temporada"] == season]
            self.assertEqual(c.summarize(group), block["total"])
            for name in c.LEAGUES.values():
                self.assertEqual(c.summarize([r for r in group if r["liga"] == name]),
                                 block["ligas"][name])

    @unittest.skipUnless(c.REVIEW.exists() and c.HIST.exists() and c.RECENT.exists(),
                         "Requiere fuentes privadas locales")
    def test_reproduccion_local(self):
        games, meta = c.inventory()
        prior = json.loads((c.OUT/"resumen.json").read_text(encoding="utf8"))
        for k in ("sha256", "temporadas", "historico"):
            self.assertEqual(meta[k], prior[k])
        with (c.OUT/"partidos.csv").open(encoding="utf8", newline="") as f:
            self.assertEqual([{k: str(v) for k, v in g.items()} for g in games],
                             list(csv.DictReader(f)))


if __name__ == "__main__":
    unittest.main()
