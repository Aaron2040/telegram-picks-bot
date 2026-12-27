"""Evaluación emparejada de los sellos prospectivos, en solo lectura."""
from collections import Counter
import math
import numpy as np
from .. import registro as r
from ..x73.comparar import bootstrap
from ..corte_sellados import LABELS, check
from .proyeccion import s, INDICES


def paired(rows, cache, now):
    status = Counter()
    pairs = []
    events = set()
    for row in rows:
        entry = cache.get(row['id'])
        start = r.parse(row['inicio'])
        if now <= start or not entry:
            status['sin final'] += 1
            continue
        if (r.parse(entry['start']) != start or not start < r.parse(entry['checked']) <= now
                or not entry.get('event') or entry['event'] in events):
            status['identidad u hora por revisar'] += 1
            continue
        events.add(entry['event'])
        y = np.asarray(entry['stats'], float)
        if y.shape != (2, len(s.FIELDS)) or not np.isfinite(y[:,s.CORE]).all():
            status['estadísticas incompletas'] += 1
            continue
        check((y[:,s.CORE]>=0).all() and abs(y[:,10].sum()-100)<.6, 'Final inconsistente')
        pairs.append((row, y))
    return pairs, status


def interval(a,b,dates):
    if len(set(dates)) < 2:
        return 'pendiente'
    lo,hi = bootstrap(a,b,dates)
    return f'[{lo:+.2f}, {hi:+.2f}]'


def decision(deltas, lower, errors, dates):
    """Delta de aciertos por partido. El criterio solo afecta a estadísticas."""
    check(len(deltas) == len(dates) <= 300 and set(errors) == set(INDICES),
          'Cohorte o especialistas incorrectos')
    if len(deltas)<300 or len(set(dates))<2:
        return 'Pendiente de 300 partidos completos y al menos dos fechas.'
    check(np.isfinite(lower) and np.isfinite(list(errors.values())).all(),
          'Resultado estadístico incompleto')
    failed = []
    if sum(deltas)<=0 or lower<=0:
        failed.append('el acierto conjunto no supera a V2 con el IC completo sobre cero')
    for j in INDICES:
        if errors[j]>0:
            failed.append('aumentó el MAE de '+LABELS[j].lower())
    if failed:
        return 'No cumple. '+', '.join(failed)+'.'
    return 'Cumple para revisión manual de estadísticas. Sin activación automática.'


def percent_bound(x):
    return f'{x:+.3g}' if 0 < abs(x) < .005 else f'{x:+.2f}'


def statistical_test(hit, mu, y, dates):
    # Reagrupar conteos enteros por fecha antes de expresar la diferencia en puntos.
    counts = hit[:,:,:,list(s.CORE)].sum(axis=(2,3))
    delta = counts[1]-counts[0]
    ci = None
    if len(set(dates))>=2:
        ci = bootstrap(counts[0], counts[1], dates) * (100/(2*len(s.CORE)))
    errors = {}
    for j in INDICES:
        diff = abs(mu[1,:,:,j]-y[:,:,j])-abs(mu[0,:,:,j]-y[:,:,j])
        errors[j] = math.fsum(diff.ravel())/diff.size
    verdict = decision(delta, ci[0] if ci is not None else None, errors, dates)
    return verdict, ci


def report(rows, cache, now, missing, limit):
    pairs, status = paired(rows, cache, now)
    n = len(pairs)
    state = 'muestra insuficiente' if n < limit else 'completa para revisión manual'
    lines = ['# X7.3-C1 frente a V2', '', f'Actualizado en UTC {r.iso(now)}', '',
             f'**{len(rows)}/{limit} sellados, {n}/{limit} finales completos, {state}.**',
             '', 'Retadores (3/3) — R1.1, M1 y X7.3-C1. X5.1 en pausa.',
             '', 'Ventana de captura de 25 horas. Sin promoción automática.', '',
             '## Criterio exclusivo de estadísticas', '',
             'Se requieren 300 pares completos, el IC del 95 % por fechas del aumento de aciertos '
             'en las nueve estadísticas estrictamente sobre cero y ningún aumento del MAE en '
             'faltas, fueras de juego, paradas ni posesión. Las reglas de 1X2 y marcador se mantienen.']
    for label, labels in [('Sellados sin puntuar', status), ('Incidencias de captura', missing)]:
        if labels:
            lines.extend(['', label, *[f'- {k} ({v})' for k,v in sorted(labels.items())]])
    if not n:
        return '\n'.join(lines+['', 'Todavía no hay pares completos para medir aciertos.', '']), n
    dates = np.array([row['partido'][1] for row,y in pairs])
    y = np.stack([y for row,y in pairs])
    mu = np.array([[row[k] for row,_ in pairs] for k in ('base','c1')], float)
    hit = np.floor(mu+.5) == np.floor(y+.5)
    verdict, ci = statistical_test(hit, mu, y, dates)
    lines += ['', verdict, '', f'{len(set(dates))} fechas. Diferencias en puntos porcentuales (C1 menos V2).',
              '', '|Grupo|Valores|V2|C1|Diferencia|IC 95 %|',
              '|---|---:|---:|---:|---:|---:|']
    for name,idx in [('Nueve comunes',s.CORE),('Cuatro especialistas',INDICES),
                     *[(LABELS[j],[j]) for j in s.CORE]]:
        ok = hit[:,:,:,list(idx)]
        a,b = ok.mean(axis=(2,3))*100
        bounds = (f'[{percent_bound(ci[0])}, {percent_bound(ci[1])}]' if name=='Nueve comunes' and ci is not None
                  else interval(a,b,dates))
        lines.append(f'|{name}|{ok[0].size}|{ok[0].sum()} ({a.mean():.2f} %)|'
                     f'{ok[1].sum()} ({b.mean():.2f} %)|{(b-a).mean():+.2f}|{bounds}|')
    lines += ['', '## Error absoluto medio por equipo',
              '', '|Estadística|V2|C1|Diferencia|IC 95 %|Respaldos V2|',
              '|---|---:|---:|---:|---:|---:|']
    for j in INDICES:
        a,b = abs(mu[:,:,:,j]-y[:,:,j]).mean(axis=2)
        count = sum(s.FIELDS[j] not in row['usados'] for row,_ in pairs)
        lines.append(f'|{LABELS[j]}|{a.mean():.3f}|{b.mean():.3f}|{(b-a).mean():+.3f}|'
                     f'{interval(a,b,dates)}|{count}|')
    lines += ['', 'Los intervalos usan 10.000 remuestreos por fecha. La posesión se mide en puntos porcentuales.',
              'Los marcadores y el 1X2 se comparten con V2.', '']
    return '\n'.join(lines), n
