"""Núcleo del archivo entrenamiento_v2.zip adaptado al historial normalizado del laboratorio.

Se conservan los pesos suministrados. Los datos y las proyecciones de los
demás modelos son de solo lectura. Se excluyen los partidos de la misma
jornada y encuentros posteriores, incluso cuando se juegan por adelantado.
"""
import datetime as dt
from collections import defaultdict
import numpy as np


# Elegidos solo con la temporada 2025-26 (media vida, regularización, prior de ascendidos)
MEDIA_VIDA, RIDGE, PRIOR_NUEVO, VENTANA = 365, 12, .1, 1100
# Elegidos solo con partidos de agosto a octubre de 2026
PESO_REMATES, PESO_V2 = .5, .75


class Modelo:
    def __init__(self, partidos, year):
        self.inicio = dt.date(year, 7, 1).toordinal()
        self.partidos = defaultdict(list)
        self.remates, self.cache = {}, {}
        for m in partidos:
            if m.score is None:
                continue
            day = dt.date.fromisoformat(m.day).toordinal()
            h, v = m.clubs
            self.partidos[m.league].append((day, h, v, *m.score, m.week))
            if m.panel and m.panel.get('real'):
                shots = np.array([r[1:3] for r in m.panel['real']], float)
                if shots.shape == (2, 2) and np.isfinite(shots).all() and (shots >= 0).all():
                    self.remates[m.league, day, h, v] = shots

    def predict(self, match, cutoff):
        day = dt.date.fromisoformat(min(match.day, cutoff)).toordinal()
        return self.goles(match.league, day, match.week, *match.clubs)

    def ajustar(self, liga, corte, jornada):
        if (liga, corte, jornada) in self.cache:
            return self.cache[liga, corte]
        filas = [r for r in self.partidos.get(liga, []) if corte - VENTANA <= r[0] < corte and r[5] < jornada]
        if len(filas) < 30:
            return None
        equipos = sorted({t for r in filas for t in r[1:3]})
        ix = {t: i for i, t in enumerate(equipos)}
        n, m = len(equipos), len(filas)
        X = np.zeros((2 * m, 2 + 2 * n))
        y, w = np.zeros(2 * m), np.zeros(2 * m)
        remates = [self.remates.get((liga, r[0], r[1], r[2])) for r in filas]
        con = [(r, s) for r, s in zip(filas, remates) if s is not None]
        if con:
            conversion = sum(r[3] + r[4] for r, _ in con) / np.maximum(1, sum(s.sum(0) for _, s in con))
        for k, r in enumerate(filas):
            for lado in (0, 1):
                i = 2 * k + lado
                X[i, 0] = 1
                X[i, 1] = 1 - lado
                X[i, 2 + ix[r[1 + lado]]] = 1
                X[i, 2 + n + ix[r[2 - lado]]] = 1
                goles = r[3 + lado]
                if remates[k] is not None:
                    calidad = float(remates[k][lado] @ (conversion * np.array([.25, .75])))
                    goles = (1 - PESO_REMATES) * goles + PESO_REMATES * calidad
                y[i] = goles
                w[i] = 2. ** (-(corte - r[0]) / MEDIA_VIDA)
        base = self.inicio if corte >= self.inicio else self.inicio - 365
        antes = {t for r in self.partidos[liga] if base - 380 <= r[0] < base for t in r[1:3]}
        prior = np.zeros(2 + 2 * n)
        for t, i in ix.items():
            if t not in antes:
                prior[2 + i], prior[2 + n + i] = -PRIOR_NUEVO, PRIOR_NUEVO
        pena = np.r_[0, 0, np.full(2 * n, RIDGE)]
        b = prior.copy()
        b[0] = np.log(max(.3, (w @ y) / w.sum()))
        for _ in range(25):
            mu = np.exp(np.clip(X @ b, -4, 3))
            paso = np.linalg.solve((X.T * (w * mu)) @ X + np.diag(pena + 1e-6),
                                   X.T @ (w * (mu - y)) + pena * (b - prior))
            b -= paso
            if np.abs(paso).max() < 1e-6:
                break
        self.cache[liga, corte] = ix, b
        return ix, b

    def goles(self, liga, corte, jornada, local, visita):
        modelo = self.ajustar(liga, corte, jornada)
        if modelo is None:
            return None
        ix, b = modelo
        n = len(ix)
        ataque = lambda t: b[2 + ix[t]] if t in ix else -PRIOR_NUEVO
        defensa = lambda t: b[2 + n + ix[t]] if t in ix else PRIOR_NUEVO
        return np.array([np.exp(b[0] + b[1] + ataque(local) + defensa(visita)),
                         np.exp(b[0] + ataque(visita) + defensa(local))])


