"""Inferencia aislada de X5 con rutas fijas. No importa el bot ni lee resultados."""
import json
from pathlib import Path
import numpy as np
from . import mercado
from .motor import FIELDS, combine, leading, poisson

CATALOG = Path(__file__).with_name('catalogo.json')


def catalogo():
    return json.loads(CATALOG.read_bytes())


def predecir(v2, especialistas, *, r4=None, desgaste=None, cuotas=None, config=None):
    """Usar solo pronósticos prepartido del mismo encuentro.

    v2 aporta probabilidad (1,X,2) y estimacion (2 x 12).
    especialistas resuelve por nombre una estimación 2 x 12 o None.
    r4 es la terna, desgaste son dos medias de gol y cuotas son las
    cinco medias decimales (1, X, 2, más de 2.5, menos de 2.5).
    """
    cfg = catalogo() if config is None else config
    base = np.asarray(v2['estimacion'],float)
    if base.shape!=(2,12) or not np.isfinite(base[:,:11]).all() or np.any(base<0):
        raise ValueError('Estimaciones V2 inválidas')
    pool = {'V2':base[None]}
    for k in cfg['fuentes_cantidades']:
        if k=='V2':
            continue
        raw = especialistas(k)
        value = np.full_like(base,np.nan) if raw is None else np.asarray(raw,float)
        if value.shape!=base.shape or np.any(value<0):
            raise ValueError('Estimación inválida de '+k)
        pool[k] = value[None]
    s,routes = combine(pool,np.array([cfg['cantidades'][k] for k in FIELDS]))
    if r4 is None:
        origin,p = 'V2',v2['probabilidad']
    else:
        origin,p = cfg['signo'],r4
    p = np.asarray(p,float)
    if p.shape!=(3,) or (p<=0).any() or not np.isclose(p.sum(),1.,atol=1e-8,rtol=0):
        raise ValueError('1X2 inválido')
    odds = np.asarray(cuotas,float)
    if odds.shape==(5,) and np.isfinite(odds).all() and (odds>1).all():
        _,grid,_ = mercado.fit(odds[None],cfg['rho'])
        score = 'M1'
    else:
        score = 'V2' if desgaste is None else 'X41-E'
        mu = base[:,0] if desgaste is None else np.asarray(desgaste,float)
        if mu.shape!=(2,) or not np.isfinite(mu).all() or (mu<0).any():
            raise ValueError('Goles inválidos')
        grid = poisson(mu[None])
    top = [dict(local=int(i),visita=int(j),probabilidad=float(grid[0,i,j]))
           for i,j in leading(grid)[0]]
    return dict(probabilidad=p.tolist(),marcadores=top,
                estimacion=[[float(v) if np.isfinite(v) else None for v in team] for team in s[0]],
                origen=dict(signo=origin,marcadores=score,cantidades=dict(zip(FIELDS,routes[0].tolist()))))
