"""Dos retadores independientes. No hay registro de producción ni acceso a resultados aquí."""
from dataclasses import dataclass
from math import exp, log, sqrt
import numpy as np
from .. import capas
from ..r2.datos import require, sign_probs


def golden(loss, lo, hi, steps, start):
    ratio = (sqrt(5)-1)/2
    candidates = [(loss(t), t) for t in (start, lo, hi)]
    a, b = hi-ratio*(hi-lo), lo+ratio*(hi-lo)
    fa, fb = loss(a), loss(b)
    for _ in range(steps):
        candidates.extend([(fa, a), (fb, b)])
        if fa < fb:
            hi, b, fb = b, a, fa
            a = hi-ratio*(hi-lo)
            fa = loss(a)
        else:
            lo, a, fa = a, b, fb
            b = lo+ratio*(hi-lo)
            fb = loss(b)
    return min(candidates)[1]


def frank(u, v, t):
    if abs(t) < 1e-7:
        return u*v
    return -np.log1p(np.expm1(-t*u)*np.expm1(-t*v)/np.expm1(-t))/t


def intervals(p):
    # Calcular desde la cola cercana para no restar valores casi iguales a uno.
    right = np.cumsum(p[::-1])[::-1]
    left = np.cumsum(p)
    reverse = left > right
    start = np.where(reverse, np.r_[right[1:], 0.], np.r_[0., left[:-1]])
    return start, start+p, reverse


def rectangle(home, away, theta):
    a,b,r = home
    c,d,s = away
    def mass(t):
        return frank(b,d,t)-frank(b,c,t)-frank(a,d,t)+frank(a,c,t)
    # Frank es simétrica bajo rotación de 180°. Invertir un solo eje cambia el signo.
    p = np.where(r == s, mass(theta), mass(-theta))
    require(np.isfinite(p).all() and np.min(p) >= -1e-12, 'Masa negativa o no finita')
    return np.maximum(0., p)


def joint(mu, theta):
    mat = capas.poisson(mu)
    if theta == 0:
        return mat
    u, v = mat.sum(1), mat.sum(0)
    out = rectangle(tuple(x[:,None] for x in intervals(u)), intervals(v), theta)
    require(np.max(abs(out.sum(1)-u)) < 1e-11 and np.max(abs(out.sum(0)-v)) < 1e-11,
            'No se conservan las marginales')
    return out/out.sum()


def fit_frank(rows):
    cells = [[], []]
    for _, _, mu, y in rows:
        mat = capas.poisson(mu)
        for i in range(2):
            cells[i].append(tuple(col[int(y[i])] for col in intervals(mat.sum(1-i))))
    home, away = (tuple(map(np.array, zip(*group))) for group in cells)
    def loss(t):
        return -np.log(rectangle(home, away, t)).sum()
    return golden(loss, -5., 5., 36, 0.)


@dataclass(frozen=True)
class State:
    mean: float = 0.
    var: float = .01
    date: int = 0


def update(attack, defence, base, count, day, sigma):
    """Momentos de la mezcla posterior de ataque y fragilidad de la defensa rival."""
    def components(z, scale):
        if z.date:
            require(z.date < day, 'Actualización duplicada o fuera de orden')
        inc = min(6., (day-z.date)/7)*scale**2 if z.date else 0.
        return ((.9, z.var+inc), (.1, z.var+9*inc))
    offset = base*exp(attack.mean+defence.mean)
    require(offset > 0 and count >= 0, 'Entrada Poisson inválida')
    mixture = []
    for pa, a in components(attack, sigma[0]):
        for pd, d in components(defence, sigma[1]):
            v = a+d
            # Moda de la suma de innovaciones, con prior N(0,v).
            step = max(0., log(max(count, 1)/offset)) if count>offset else 0.
            for _ in range(16):
                mu = offset*exp(step)
                delta = (count-mu-step/v)/(mu+1/v)
                step += delta
                if abs(delta) < 1e-12:
                    break
            mu = offset*exp(step)
            evidence = pa*pd*exp(count*step-mu-.5*step**2/v)/sqrt(1+mu*v)
            mixture.append((evidence, a, d, step/v, mu/(1+mu*v)))
    total = sum(p[0] for p in mixture)
    def project(z, idx):
        mean = sum(r[0]*r[idx]*r[3] for r in mixture)/total
        var = sum(r[0]*(r[idx]-r[idx]**2*r[4]+(r[idx]*r[3]-mean)**2)
                  for r in mixture)/total
        require(var > 0, 'Varianza inválida')
        return State(z.mean+mean, var, day)
    return project(attack, 1), project(defence, 2), offset


def pairs(clubs):
    return (((clubs[0],0),(clubs[1],1)), ((clubs[1],0),(clubs[0],1)))


def advance(states, row, sigma):
    day, clubs, mu, y = row
    loss = 0.
    for i, (a, d) in enumerate(pairs(clubs)):
        att, deff, mean = update(states.get(a, State()), states.get(d, State()),
                                 float(mu[i]), int(y[i]), day, sigma)
        states[a], states[d] = att, deff
        loss += mean-y[i]*log(mean)
    return loss


def multipliers(states, clubs, day):
    require(all(z.date < day for z in states.values()), 'Fecha de estado inválida')
    return np.array([exp(states.get(a, State()).mean+states.get(d, State()).mean)
                     for a,d in pairs(clubs)])


def fit_dynamics(rows):
    def objective(params):
        states = {}
        scales = tuple(map(exp, params))
        return sum(advance(states, row, scales) for row in rows) + sum(
            .5*(value-log(.04))**2 for value in params)
    params = [log(.04)]*2
    for _ in range(3):
        for j in range(2):
            def profile(v):
                trial = params.copy()
                trial[j] = v
                return objective(trial)
            params[j] = golden(profile, log(.002), log(.25), 14, params[j])
    return list(map(exp, params))


def predict(ref, theta, scale):
    """La terna se deriva de la rama UEFA. El ranking se obtiene de la rama del panel."""
    return {
        'V2': (capas.poisson(ref.mu), np.array(capas.calibrated(ref.raw))),
        'X7.1': (joint(ref.mu, theta), np.array(capas.calibrated(sign_probs(joint(ref.uefa, theta))))),
        'X7.2': (capas.poisson(ref.mu*scale), np.array(capas.calibrated(
            sign_probs(capas.poisson(ref.uefa*scale)))))}
