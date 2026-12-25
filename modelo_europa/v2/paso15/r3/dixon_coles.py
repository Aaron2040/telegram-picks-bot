"""Corrección R3.1. Un único parámetro sobre intensidades prepartido congeladas."""
from dataclasses import dataclass
from math import isfinite
import numpy as np
from .. import capas as c
from ..r2.datos import Fixture, Ref, require, sign_probs

VERSION = "R3.1"
PRECISION = 1 / .10**2
EPS = 1e-9
LOW = ((0, 0), (0, 1), (1, 0), (1, 1))


@dataclass(frozen=True)
class Evidence:
    game: Fixture
    slope: float
    lower: float
    upper: float


@dataclass(frozen=True)
class Fit:
    rho: float
    n: int
    informative: int
    through: str
    last_week: int


def bounds(mu):
    h, a = mu
    require(min(mu) > 0 and all(map(isfinite, mu)), "Intensidad inválida")
    return -(1-EPS) / max(h, a), (1-EPS) / max(h*a, 1.)


def slopes(mu):
    h, a = mu
    return (-h*a, h, a, -1.)


def observation(game, ref, score):
    low, high = bounds(ref.mu)
    slope = slopes(ref.mu)[LOW.index(score)] if score in LOW else 0.
    return Evidence(game, slope, low, high)


def eligible(target, game):
    return game.day < target.day and (game.league != target.league or game.week < target.week)


def fit(target, past):
    """Solo recibe etiquetas observadas en fechas anteriores. Objetivo cóncavo."""
    require(all(eligible(target, row.game) for row in past), "Dato fuera del corte")
    terms = np.asarray([row.slope for row in past if row.slope], dtype=float)
    through = max((row.game.day for row in past), default="")
    last_week = max((row.game.week for row in past if row.game.league == target.league), default=0)
    rho = 0.
    if len(terms) and terms.sum() != 0:
        lo = max(row.lower for row in past)
        hi = min(row.upper for row in past)
        require(lo < 0 < hi, "Sin intervalo factible para rho")
        # Derivada estrictamente decreciente. También cubre máximos en los extremos.
        for _ in range(60):
            mid = (lo + hi) / 2
            grad = np.sum(terms / (1 + mid*terms)) - PRECISION*mid
            if grad > 0:
                lo = mid
            else:
                hi = mid
        rho = (lo + hi) / 2
    return Fit(rho, len(past), len(terms), through, last_week)


def correct(mu, rho):
    base = c.poisson(mu)
    factors = 1. + np.asarray(slopes(mu)).reshape(2, 2)*rho
    require(np.isfinite(factors).all() and factors.min() > 0, "Factores inválidos")
    out = base.copy()
    out[:2, :2] *= factors
    require(abs(out.sum()-1) < 1e-12 and out.min() >= 0, "Masa inválida")
    for axis in (0, 1):
        require(max(abs(base.sum(axis=axis)-out.sum(axis=axis))) < 1e-12, "Marginal alterada")
    return out


def predict(ref, fitted):
    """No recibe el resultado objetivo. Las dos ramas comparten rho y conservan su base."""
    limits = [bounds(x) for x in (ref.mu, ref.uefa)]
    rho = min(min(x[1] for x in limits), max(max(x[0] for x in limits), fitted.rho))
    original = c.poisson(ref.mu)
    p = np.array(c.calibrated(ref.raw))
    if not rho:
        return (original, p, original.copy(), p.copy()), rho
    matrix = correct(ref.mu, rho)
    q = np.array(c.calibrated(sign_probs(correct(ref.uefa, rho))))
    require(abs(sum(q)-1) < 1e-12 and q.min() > 0, "Terna inválida")
    return (original, p, matrix, q), rho
