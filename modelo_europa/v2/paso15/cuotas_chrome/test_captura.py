"""Ejemplos sintéticos. Ninguna prueba usa Internet o los registros del proyecto."""
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

import captura as c

NOW = datetime(2026, 12, 29, 14, 15, tzinfo=timezone.utc)
KEY = "ENG_20261229T1930_hull_vs_leeds"
HEADER = "match_id,event_id,bookmaker,market,scope,line,selection,selection_index,odds,odds_open\n"


def om(rows):
    return HEADER + "".join(
        f"{KEY},event,{book},{market},{scope},{line},{side},0,{price},9.99\n"
        for book, market, scope, line, side, price in rows)


def total(side, price, book="B", line="2.5", scope="full_time"):
    return book, "over_under", scope, line, side, price


class CaptureTests(unittest.TestCase):
    def test_ciclo_no_duplica_y_aisla_caidas(self):
        def fetch(url):
            if url == c.FD:
                return "Div,Date,Time,HomeTeam,AwayTeam,B365H,B365D,B365A,B365>2.5,B365<2.5\n"
            if url == c.OM["ENG"]:
                return om([total("over", 2), total("under", 1.9)])
            if url == c.OM["GER"]:
                raise TimeoutError
            return None

        self.assertFalse(c.run(self.db, fetch, lambda: NOW))
        self.assertTrue(c.run(self.db, fetch, lambda: NOW))
        self.assertEqual(c.coverage(self.db, NOW)["ENG"], (0, 1, 0, 0))
        self.assertEqual(self.db.execute("SELECT count(*) FROM cuotas").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM actividad").fetchone()[0], 11)

    def test_chrome_lee_texto_y_descarga_con_red_simulada(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True)
            page = browser.new_page(accept_downloads=True)
            page.set_default_timeout(4000)
            page.route(c.OM['ENG'], lambda r: r.fulfill(content_type='text/plain', body='uno,dos\n1,2\n'))
            page.route(c.FD, lambda r: r.fulfill(content_type='text/csv',
                       headers={'Content-Disposition': 'attachment; filename=fixtures.csv'}, body='uno,dos\n1,2\n'))
            page.route(c.OM['DEN'], lambda r: r.fulfill(status=404, body='ausente'))
            self.assertEqual(c.download(page, c.OM['ENG']).strip(), 'uno,dos\n1,2')
            self.assertEqual(c.download(page, c.FD).strip(), 'uno,dos\n1,2')
            self.assertIsNone(c.download(page, c.OM['DEN']))
            with self.assertRaises(ValueError):
                c.download(page, 'https://example.org/file.csv')
            browser.close()

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        c.prepare(self.db)
        self.addCleanup(self.db.close)

    def test_no_mezcla_casas_lineas_ni_periodos(self):
        data = om([total("over", 2), total("under", 2, book="C"),
                   total("under", 2, line="3.5"), total("under", 2, scope="first_half")])
        self.assertEqual(c.open_matchday(data, "ENG", NOW), [])

    def test_1x2_completo_usa_precio_actual_y_orden_correcto(self):
        data = om([("B", "home_draw_away", "full_time", "", s, p)
                   for s, p in [("away", 4), ("home", 1.9), ("draw", 3)]])
        row, = c.open_matchday(data, "ENG", NOW)
        self.assertEqual(row.prices, (1.9, 3., 4.))
        self.assertEqual(row.start, NOW.replace(hour=19, minute=30))
        self.assertFalse(c.open_matchday(data, "ENG", row.start))
        self.assertFalse(c.open_matchday(data, "ESP", NOW))

    def test_excluye_precios_invalidos_y_conflictos(self):
        for bad in ("nan", "inf", 0, 1, "", "no"):
            self.assertFalse(c.open_matchday(om([total("over", 2), total("under", bad)]), "ENG", NOW))
        self.assertFalse(c.open_matchday(om([total("over", 2), total("over", 3),
                                             total("under", 2)]), "ENG", NOW))

    def test_fd_hora_britanica_cuotas_previas_y_sin_suplir_con_cierre(self):
        head = "Div,Date,Time,HomeTeam,AwayTeam,B365H,B365D,B365A,B365>2.5,B365<2.5,B365CA,HC,HY\n"
        line = "E0,14/08/2026,16:00,A,B,2,3,,1.75,2.1,5,7,3\n"
        text = head + line + line.replace("E0,", "E1,")
        t = NOW.replace(month=8, day=14)
        row, = c.football_data(text, t)
        self.assertEqual((row.market, row.line, row.prices), ("goles", 2.5, (1.75, 2.1)))
        self.assertEqual(row.start, t.replace(hour=15, minute=0))
        self.assertFalse(c.football_data(text, NOW))
        with self.assertRaises(ValueError):
            c.football_data("<html>Login</html>", NOW)

    def test_complementos_separan_tarjetas_corners_y_no_aceptan_futuros(self):
        data = ("league,home,away,start_utc,captured_utc,source,book,market,line,over,under\n"
                "DEN,A,B,2026-12-30T14:00Z,2026-12-29T14:00Z,archivo,B,corners,9.5,2,1.7\n"
                "DEN,A,B,2026-12-30T14:00Z,2026-12-29T14:00Z,archivo,B,amarillas,3.5,2,1.9\n")
        rows = c.extra(data, NOW)
        self.assertEqual({r.market for r in rows}, {"corners", "amarillas"})
        self.assertFalse(c.extra(data, NOW - timedelta(hours=1)))
        self.assertFalse(c.extra(data, NOW + timedelta(days=1)))
        self.assertEqual(c.save(self.db, rows, NOW), 2)
        self.assertEqual(c.save(self.db, rows, NOW), 0)
        self.assertEqual(c.coverage(self.db, NOW)["DEN"], (0, 0, 1, 1))
        self.assertEqual(len(c.coverage(self.db, NOW)), 10)

    def test_historial_inmutable_y_cobertura_por_partido(self):
        data = om([total("over", 2), total("under", 1.9)])
        for i in (0, 1):
            t = NOW + timedelta(hours=i)
            self.assertEqual(c.save(self.db, c.open_matchday(data, "ENG", t), t), 1)
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("DELETE FROM cuotas")
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("UPDATE cuotas SET mercado = 'falso'")
        self.assertEqual(self.db.execute("SELECT count(*) FROM cuotas").fetchone()[0], 2)
        self.assertEqual(c.coverage(self.db, t)["ENG"], (0, 1, 0, 0))
        self.assertEqual(c.coverage(self.db, t + timedelta(days=1))["ENG"], (0, 0, 0, 0))

    def test_cuota_de_descargas_se_reserva_antes_de_navegar(self):
        self.assertFalse(c.reserve(self.db, "FD", NOW - timedelta(hours=1)))
        self.assertTrue(c.reserve(self.db, "FD", NOW))
        self.assertFalse(c.reserve(self.db, "FD", NOW + timedelta(minutes=1)))
        self.assertTrue(c.reserve(self.db, "FD", NOW + timedelta(days=3, hours=4)))
        self.assertFalse(c.reserve(self.db, "FD", NOW + timedelta(days=7, minutes=-5)))
        self.assertTrue(c.reserve(self.db, "FD", NOW + timedelta(days=7, minutes=1)))
        self.assertTrue(c.reserve(self.db, "OM", NOW))
        self.assertFalse(c.reserve(self.db, "OM", NOW + timedelta(hours=1)))

    def test_rechaza_otras_paginas(self):
        self.assertFalse(c.allowed("https://example.org/fixtures.csv"))
        self.assertFalse(c.allowed("https://football-data.co.uk.ejemplo.org/fixtures.csv"))
        self.assertFalse(c.allowed("https://football-data.co.uk/fixtures.csv?x=foo"))
        self.assertTrue(c.allowed("https://football-data.co.uk/fixtures.csv"))


if __name__ == "__main__":
    unittest.main()
