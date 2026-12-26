"""X1a rodante menos núcleo rodante, sin entrenar ni seleccionar otra vez."""
import csv
from collections import defaultdict
from math import lgamma
import numpy as np
from .informe import match, ROOT, TARGETS, prepare

REPS = 10_000
SEED = 2612


def pairs(rows, games):
    index = {match(g): g for g in games if g['y'] == 2024}
    seen = defaultdict(dict)
    for row in rows:
        if row['modo'] != 'rodante':
            continue
        key, model = row['partido'], row['modelo']
        g = index[key]
        if (str(g['day']), g['lg']) != (row['fecha'], row['liga']):
            raise ValueError('Identidad incompatible')
        if model in seen[key]:
            raise ValueError('Fila duplicada')
        seen[key][model] = row
    if set(seen) != set(index):
        raise ValueError('Faltan partidos')
    for key, both in sorted(seen.items()):
        if set(both) != {'nucleo', 'X1a'}:
            raise ValueError('Pareja incompleta')
        yield index[key], both['nucleo'], both['X1a']


def score(row, k, actual):
    fields = [row[k+'_'+side] for side in ('local', 'visita')]
    if fields == ['', '']:
        return {}
    mu = np.array(fields, float)
    y = np.array(actual[k], float)
    if not np.isfinite([mu, y]).all():
        raise ValueError('Valor ausente')
    out = {'MAE_'+k: abs(mu-y).mean(),
           'exactos_'+k: (np.floor(mu+.5) == np.floor(y+.5)).mean()}
    if k == 'goles':
        p = np.array([row[s] for s in ('p1', 'px', 'p2')], float)
        if not np.isclose(p.sum(), 1) or min(p) <= 0 or min(mu) <= 0:
            raise ValueError('Distribución inválida')
        sign = int(1-np.sign(y[0]-y[1]))
        real = f'{int(y[0])}-{int(y[1])}'
        out.update(signo=float(p.argmax() == sign),
                   principal=float(row['principal'] == real),
                   top3=float(real in [row[c] for c in ('principal', 'segundo', 'tercero')]),
                   logloss=-np.log(p[sign]),
                   RPS=np.mean(np.cumsum(p-np.eye(3)[sign])[:2]**2),
                   loss_marcador=sum(m-v*np.log(m)+lgamma(v+1) for m, v in zip(mu, y)))
    return out


def bootstrap(days, values):
    dates, idx = np.unique(days, return_inverse=True)
    n = len(dates)
    w = np.random.default_rng(SEED).multinomial(n, np.full(n, 1/n), size=REPS)
    count = w @ np.bincount(idx)
    for name, scores in values.items():
        a, b = np.array(scores).T
        delta = b-a
        sample = (w @ np.bincount(idx, weights=delta))/count
        lo, hi = np.quantile(sample, [.025, .975])
        hits = name in ('signo','principal','top3') or name.startswith('exactos_')
        units = len(days)*(2 if name.startswith('exactos_') else 1)
        yield dict(metrica=name, n=len(days), fechas=n, remuestreos=REPS,
                   nucleo=a.mean(), X1a=b.mean(), delta=delta.mean(), ic025=lo, ic975=hi,
                   aciertos_extra=int(round(delta.mean()*units)) if hits else '')


def calculate():
    with (ROOT/'predicciones.csv').open(encoding='utf8') as stream:
        matches = list(pairs(csv.DictReader(stream), prepare()))
    if len(matches) != 3208:
        raise ValueError('Muestra distinta de la congelada')
    for k in TARGETS:
        days, results = [], defaultdict(list)
        for game, a, b in matches:
            left, right = (score(row, k, game['actual']) for row in (a,b))
            if left.keys() != right.keys():
                raise ValueError('Cobertura desigual')
            if left:
                days.append(str(game['day']))
                for name in left:
                    results[name].append((left[name], right[name]))
        yield from bootstrap(days, results)


def export():
    rows = list(calculate())
    if len(rows) != 2*len(TARGETS)+6:
        raise ValueError('Faltan objetivos')
    with (ROOT/'rodantes.csv').open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# X1c | X1a rodante menos núcleo rodante', '',
             'Contraste exploratorio sobre 2024/25. Se usó esa campaña para elegir configuraciones. '
             'Los intervalos son condicionales a esa selección, sin corrección por comparaciones múltiples. '
             'No validan una mejora futura.', '',
             'Se cruzan las [previsiones existentes](predicciones.csv) con los resultados locales. '
             '10.000 remuestreos pareados de fechas completas con reemplazo, semilla 2612. '
             'Se pondera por encuentros y se toman los percentiles 2,5 y 97,5. '
             'Se excluyen únicamente pares sin predicción para el objetivo.', '',
             'N cuenta partidos. Los aciertos exactos por estadística se calculan sobre 2 × N equipos '
             'redondeando al entero más próximo. Las tasas están en % y sus diferencias en puntos '
             'porcentuales. Para errores y pérdidas, una diferencia negativa favorece a X1a.', '',
             '| Métrica | N | Fechas | Núcleo | X1a | Diferencia | IC 95 % | Aciertos extra |',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for row in rows:
        s = 100 if row['aciertos_extra'] != '' else 1
        a,b,d,l,h = (s*row[k] for k in ('nucleo','X1a','delta','ic025','ic975'))
        lines.append(f"| {row['metrica']} | {row['n']} | {row['fechas']} | {a:.5f} | {b:.5f} "
                     f"| {d:+.5f} | [{l:+.5f}, {h:+.5f}] | {row['aciertos_extra']} |")
    lines.extend(['','[CSV con tasas en escala 0 a 1](rodantes.csv). '
                  'Reproducir con `python -m modelo_europa.v2.paso15.x1c.contraste`.'])
    (ROOT/'RODANTES.md').write_text('\n'.join(lines)+'\n', encoding='utf8')


if __name__ == '__main__':
    export()
