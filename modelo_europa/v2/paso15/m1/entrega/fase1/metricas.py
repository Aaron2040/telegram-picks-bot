"""Métricas emparejadas. Todos los métodos comparten bloques de fechas."""
import numpy as np
from desarrollo import check, FLOOR

MEASURES = ('ll_marcador', 'top1', 'top3', 'acierto_1x2', 'll_1x2', 'rps',
            'p_empate', 'empate_real', 'brecha_empate')
REPS, SEED = 10000, 2627


def from_matrix(grid):
    return np.array([np.tril(grid, -1).sum(), grid.trace(), np.triu(grid, 1).sum()]), grid


def describe(pred, y):
    p, z = pred
    check(p.shape == (3,) and np.isfinite(p).all() and min(p) >= 0
          and abs(p.sum()-1) < 1e-12, '1X2 inválido')
    check(np.isfinite(z).all() and z.min() >= 0 and abs(z.sum()-1) < 1e-12
          and z.shape[0] == z.shape[1] and 0 <= min(y) <= max(y) < len(z), 'Matriz inválida')
    top = np.argsort(-z.ravel(), kind='stable')[:3]
    ranks = [divmod(int(i), len(z)) for i in top]
    info = dict(zip(('p_1', 'p_x', 'p_2'), p.tolist()))
    info['p_resultado'] = float(z[y])
    for i, pair in enumerate(ranks, 1):
        info['marcador_'+str(i)] = '%d-%d' % pair
        info['p_marcador_'+str(i)] = float(z[pair])
    return info


def score(info, y):
    p = np.array([info[name] for name in ('p_1', 'p_x', 'p_2')])
    sign = 0 if y[0] > y[1] else 2 if y[0] < y[1] else 1
    rps = ((p[0]-int(sign == 0))**2+(p[0]+p[1]-int(sign <= 1))**2)/2
    top = [info['marcador_'+str(i)] for i in range(1, 4)]
    actual = '%d-%d' % y
    return [-np.log(max(info['p_resultado'], FLOOR)), int(actual == top[0]),
            int(actual in top), int(np.argmax(p) == sign), -np.log(max(p[sign], FLOOR)),
            rps, p[1], int(sign == 1), p[1]-int(sign == 1)]


def intervals(days, values):
    dates, idx = np.unique(days, return_inverse=True)
    size = np.bincount(idx)
    total = np.zeros((len(dates), values.shape[1]))
    np.add.at(total, idx, values)
    rng = np.random.default_rng(SEED)
    # Frecuencias multinomiales equivalentes a extraer fechas con reemplazo.
    draws = rng.multinomial(len(dates), np.full(len(dates), 1/len(dates)), size=REPS)
    means = (draws @ total) / (draws @ size)[:, None]
    return np.stack([values.mean(0), *np.percentile(means, [2.5, 97.5], axis=0)], axis=1)


def block(rows, models):
    days = [r['key'][2] for r in rows]
    result = dict(n=len(rows), fechas=len(set(days)), metodos={}, diferencias={})
    if not rows:
        return result
    data = {name: np.array([r['scores'][name] for r in rows]) for name in models}
    diff = {name: data['M1']-a for name, a in data.items() if name != 'M1'}
    ci = intervals(days, np.column_stack([*data.values(), *diff.values()])).tolist()
    for name, a in data.items():
        stats = dict(zip(MEASURES, ci[:len(MEASURES)]))
        del ci[:len(MEASURES)]
        stats['aciertos'] = [int(i) for i in a[:, 1:4].sum(0)]
        stats['tramos'] = []
        bins = np.minimum((10*a[:, 6]).astype(int), 9)
        for j in np.unique(bins):
            group = a[bins == j]
            stats['tramos'].append(dict(desde=int(j)*10, n=len(group), p=float(group[:, 6].mean()),
                                        real=float(group[:, 7].mean()), empates=int(group[:, 7].sum())))
        result['metodos'][name] = stats
    for name in diff:
        result['diferencias'][name] = dict(zip(MEASURES, ci[:len(MEASURES)]))
        del ci[:len(MEASURES)]
    return result


def tables(rows, models):
    leagues = sorted({r['key'][1] for r in rows})
    def subset(group):
        return dict(total=block(group, models),
                    ligas={lg: block([r for r in group if r['key'][1] == lg], models)
                           for lg in leagues})
    return dict(principal=subset(rows), sensibilidad=subset([r for r in rows if not r['alto']]))


def passes(total):
    b = total['diferencias']['B']
    return bool(b['ll_marcador'][2] < 0 and
                total['metodos']['M1']['aciertos'][1] >= total['metodos']['B']['aciertos'][1])
