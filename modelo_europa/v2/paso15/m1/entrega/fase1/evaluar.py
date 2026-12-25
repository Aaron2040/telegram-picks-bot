"""Evaluación única de M1. El informe se genera posteriormente desde los resultados."""
from pathlib import Path
from collections import Counter
import io
import platform

from desarrollo import (M1, OUT, LOCK, KEY, DEV, c, check, read, seal, solve, source,
                        utc, csv, np)
import referencias as ref
import metricas as met

MODELS = ('M1', 'B', 'H2', 'Frecuencia', 'V2')
REPORT = OUT/'resumen.json'
TRACE = OUT/'partidos.csv'
START = OUT/'inicio.txt'


def prepare():
    frozen = read(LOCK)
    for filename, digest in frozen['sha256'].items():
        check(c.digest(M1/filename) == digest, 'Cambió el desarrollo congelado')
    check(frozen['temporadas'] == list(DEV) and len(frozen['curva']) == 21
          and min(frozen['curva'], key=lambda a: a['log_loss'])['rho'] == frozen['rho'],
          'Congelación inválida')
    folder, stamps = ref.inputs()
    cores, panel = ref.cores(), ref.current(folder)
    games = source([*DEV, '2025/26', '2026/27'])
    rates, grids, residuals = solve(games, frozen['rho'])
    counts = np.array(frozen['frecuencias'])
    check(counts.sum() == frozen['n'] == sum(k[0] in DEV for k in games), 'N desarrollo')
    freq = met.from_matrix(counts/counts.sum())
    batches = {'historico': [], 'secundario': []}
    audit, flagged = [], []
    for i, (k, (y, _)) in enumerate(games.items()):
        pred = {'M1': met.from_matrix(grids[i])}
        cutoff, week = '', ''
        if k[0] in DEV:
            sample = 'desarrollo'
        elif k[0] == '2025/26':
            sample = 'sin_prevision_nucleo'
            if k in cores:
                other, cutoff = cores[k]
                pred.update(other)
                pred['Frecuencia'] = freq
                sample = 'historico'
        else:
            sample = 'sin_par_v2'
            if k in panel:
                v2, actual, week, cutoff = panel[k]
                check(y == actual, 'Conflicto de resultado en el cruce')
                sample = 'secundario'
                pred['V2'] = v2
        high = bool(residuals[i] > 0.03)
        extra = dict(muestra=sample, jornada=week, ultimo_dato_referencia=cutoff,
                     lambda_local=rates[i, 0], lambda_visita=rates[i, 1],
                     residuo=residuals[i], residuo_alto=int(high))
        if high:
            flagged.append([*k, sample, float(residuals[i])])
        item = dict(key=k, y=y, alto=high, extra=extra,
                    pred={n: met.describe(f, y) for n, f in pred.items()})
        audit.append(item)
        if sample in batches:
            batches[sample].append(item)
    # Conservar también la V2 disponible fuera de la intersección, sin puntuarla.
    for k in sorted(panel.keys()-games.keys()):
        v2, y, week, cutoff = panel[k]
        audit.append(dict(key=k, y=y, extra=dict(muestra='v2_sin_par_m1', jornada=week,
                          ultimo_dato_referencia=cutoff), pred={'V2': met.describe(v2, y)}))
    check(len(batches['historico']) == 2857 and len(batches['secundario']) == 1222,
          'Cambio en las intersecciones verificadas antes de evaluar')
    return frozen, stamps, audit, batches, flagged


def export(audit):
    dest = io.StringIO()
    fields = [*KEY, 'resultado', *audit[0]['extra']]
    for model in MODELS:
        fields.extend(model+'_'+name for name in audit[0]['pred']['M1'])
    writer = csv.DictWriter(dest, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for r in sorted(audit, key=lambda a: a['key']):
        row = dict(zip(KEY, r['key']))
        row.update(resultado='%d-%d' % r['y'], **r['extra'])
        for name, info in r['pred'].items():
            row.update({name+'_'+key: value for key, value in info.items()})
        writer.writerow(row)
    return dest.getvalue()


def run():
    check(not any(p.exists() for p in (REPORT, TRACE, START)), 'Evaluación ya iniciada o cerrada')
    frozen, stamps, audit, batches, flagged = prepare()
    trace = export(audit)
    start = utc()
    check(start > frozen['congelado'], 'Reloj UTC incoherente')
    with START.open('x', encoding='utf8', newline='\n') as f:
        f.write(start+' UTC\nSHA-256 congelado.json '+c.digest(LOCK)+'\n')
    # Único punto de puntuación. Las sensibilidades reutilizan las mismas contribuciones.
    comparisons = {}
    for sample, rows in batches.items():
        names = tuple(rows[0]['pred'])
        for item in rows:
            check(tuple(item['pred']) == names, 'No son pares completos')
            item['scores'] = {model: met.score(info, item['y']) for model, info in item['pred'].items()}
        comparisons[sample] = met.tables(rows, names)
    with TRACE.open('x', encoding='utf8', newline='') as f:
        f.write(trace)
    status = met.passes(comparisons['historico']['principal']['total'])
    seal(REPORT, dict(fase=1, inicio=start, fin=utc(), rho=frozen['rho'], pasa=status,
                      decision='esperar_confirmacion' if status else 'cerrar_m1',
                      desarrollo=frozen['n'], registros=Counter(r['extra']['muestra'] for r in audit),
                      residuo_alto=flagged, replicas=met.REPS, semilla=met.SEED,
                      intervalos=['media', 'percentil_2.5', 'percentil_97.5'],
                      diferencia='M1 menos referencia', orden_aciertos=['top1', 'top3', '1X2'],
                      sha256_referencias=stamps, sha256_partidos=c.digest(TRACE),
                      sha256_fase1={p.name: c.digest(p) for p in
                                     [LOCK, START, OUT/'desarrollo.py', OUT/'referencias.py',
                                      OUT/'metricas.py', Path(__file__)]},
                      versiones=dict(python=platform.python_version(), numpy=np.__version__),
                      **comparisons))
    print('Filtro histórico superado', status, 'residuos altos', len(flagged))


if __name__ == '__main__':
    run()
