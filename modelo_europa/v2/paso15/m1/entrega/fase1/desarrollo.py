"""M1, fase 1. Selección limitada a 2023/24 y 2024/25."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

import numpy as np

OUT = Path(__file__).resolve().parent
M1 = OUT.parents[1]
STEP = M1.parent
ROOT = STEP.parents[2]
sys.path.insert(0, str(ROOT))
from modelo_europa.v2.paso15.m1 import cobertura as c, mercado as m

PLAN = OUT/'REGISTRO.md'
LOCK = OUT/'congelado.json'
DEV = ('2023/24', '2024/25')
KEY = c.FIELDS[:5]
FLOOR = 1e-15


def utc():
    return datetime.now(timezone.utc).isoformat()


def read(f):
    return json.loads(f.read_bytes())


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def seal(path, obj):
    text = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
    with path.open('x', encoding='utf8', newline='\n') as f:
        f.write(text+'\n')


def key(row):
    return tuple(row[k] for k in KEY)


def source(seasons):
    # Releer el proveedor a precisión completa solo para las temporadas solicitadas.
    meta = read(M1/'entrega/fase0/resumen.json')
    with (M1/'entrega/fase0/partidos.csv').open(encoding='utf8') as f:
        valid = {key(x): x for x in csv.DictReader(f)
                 if x['temporada'] in seasons and x['estado'] == 'apto'}
    check(len(valid) == sum(meta['temporadas'][s]['total']['aptos'] for s in seasons),
          'Censo de fase 0 incompleto')
    items = {}
    for season in seasons:
        year = int(season[:4])
        for code in c.LEAGUES:
            if code == 'DNK':
                continue
            if year == 2026:
                f, label = c.RECENT/(code+'.csv'), 'parcial/'+code+'.csv'
            else:
                rel = season[2:].replace('/', '')+'/'+code+'.csv'
                f, label = c.HIST/rel, 'historico/'+rel
            check(c.digest(f) == meta['sha256'][label], 'Fuente distinta a fase 0')
            try:
                text = f.read_text(encoding='utf-8-sig')
            except UnicodeDecodeError:
                text = f.read_text(encoding='cp1252')
            for row in csv.DictReader(text.splitlines()):
                record = c.classify(row, code, year, {})
                k = key(record)
                if k not in valid:
                    continue
                check(k not in items and all(str(v) == valid[k][b] for b, v in record.items()),
                      'Identidad, resultado o mercado distinto')
                items[k] = (tuple(map(int, record['resultado'].split('-'))),
                            [float(row[col]) for col in c.ONE+c.TOTAL])
    check(items.keys() == valid.keys(), 'Faltan partidos de fase 0')
    return dict(sorted(items.items()))


def matrices(x, rho):
    # Vectorización de mercado.matriz. Invalidar los pasos de prueba fuera del dominio.
    h, a = np.exp(x).T
    k = np.arange(m.N)
    def pmf(v):
        return np.exp(-v[:, None]) * v[:, None]**k / m.FACT
    z = pmf(h)[:, :, None] * pmf(a)[:, None, :]
    z[:, 0, 0] *= 1 - h*a*rho
    z[:, 0, 1] *= 1 + h*rho
    z[:, 1, 0] *= 1 + a*rho
    z[:, 1, 1] *= 1 - rho
    bad = (z < 0).any(axis=(1, 2))
    z[bad] = np.nan
    return z / z.sum((1, 2), keepdims=True)


def fit(odds, rho):
    # Mismos objetivos, diferencias finitas, pasos y tolerancias que mercado.ajustar.
    values = np.asarray(odds, float)
    check(values.ndim == 2 and values.shape[1] == 5 and np.isfinite(values).all()
          and (values > 1).all(), 'Mercados incompletos')
    u = 1/values
    target = np.column_stack((u[:, :3]/u[:, :3].sum(1)[:, None],
                              u[:, 3]/u[:, 3:].sum(1)))
    x = np.tile(np.log([1.4, 1.1]), (len(u), 1))
    lam = np.full(len(u), 1e-3)
    idx = np.arange(len(u))
    def totals(z):
        return z.reshape(-1, m.N**2) @ m.MASKS.reshape(4, -1).T
    for _ in range(60):
        if not len(idx):
            break
        v = x[idx]
        base = totals(matrices(v, rho))
        r = base-target[idx]
        j = np.stack([(totals(matrices(v+d, rho))-base)/1e-6
                      for d in np.eye(2)*1e-6], axis=2)
        t = j.transpose(0, 2, 1)
        step = np.linalg.solve(t@j+lam[idx, None, None]*np.eye(2), -t@r[:, :, None])[:, :, 0]
        post = totals(matrices(v+step, rho))-target[idx]
        better = (post**2).sum(1) < (r**2).sum(1)
        x[idx[better]] += step[better]
        lam[idx] *= np.where(better, 1/3, 10)
        idx = idx[np.abs(step).max(1) >= 1e-9]
    z = matrices(x, rho)
    check(np.isfinite(z).all() and (z >= 0).all(), 'Ajuste inadmisible')
    return np.exp(x), z, abs(totals(z)-target).max(1)


def solve(games, rho):
    odds = [row[1] for row in games.values()]
    blocks = [fit(odds[i:i+512], rho) for i in range(0, len(odds), 512)]
    return tuple(np.concatenate(arr) for arr in zip(*blocks))


def train():
    check(not LOCK.exists(), 'El desarrollo ya se congeló')
    stamp = utc()
    games = source(DEV)
    scores = np.array([v[0] for v in games.values()])
    check((scores < m.N).all(), 'Marcador fuera de soporte')
    counts = np.zeros((m.N, m.N), int)
    np.add.at(counts, tuple(scores.T), 1)
    curve = []
    for tick in range(-15, 6):
        rho = tick/100
        _, matrix, _ = solve(games, rho)
        loss = -np.log(np.maximum(FLOOR, matrix[np.arange(len(games)), *scores.T])).mean()
        curve.append(dict(rho=rho, log_loss=float(loss)))
    best = min(curve, key=lambda a: a['log_loss'])
    files = [PLAN, Path(__file__), M1/'mercado.py', M1/'cobertura.py',
             M1/'entrega/fase0/resumen.json', M1/'entrega/fase0/partidos.csv']
    seal(LOCK, dict(inicio=stamp, congelado=utc(), temporadas=list(DEV), n=len(games),
                    rho=best['rho'], curva=curve, frecuencias=counts.tolist(),
                    sha256={str(f.relative_to(M1).as_posix()): c.digest(f) for f in files}))
    print('Desarrollo congelado', len(games), best)


if __name__ == '__main__':
    train()
