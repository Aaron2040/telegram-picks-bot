"""Evaluación emparejada de los sellos prospectivos, en solo lectura."""
from collections import Counter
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


def report(rows, cache, now, missing, limit):
    pairs, status = paired(rows, cache, now)
    n = len(pairs)
    state = 'muestra insuficiente' if n < limit else 'completa para revisión manual'
    lines = ['# X7.3-C1 frente a V2', '', f'Actualizado en UTC {r.iso(now)}', '',
             f'**{len(rows)}/{limit} sellados, {n}/{limit} finales completos, {state}.**',
             '', 'Retadores reservados (4/4) — R1.1, M1, X5.1 y X7.3-C1.',
             '', 'Ventana de captura de 25 horas. Sin promoción automática.']
    for label, labels in [('Sellados sin puntuar', status), ('Incidencias de captura', missing)]:
        if labels:
            lines.extend(['', label, *[f'- {k} ({v})' for k,v in sorted(labels.items())]])
    if not n:
        return '\n'.join(lines+['', 'Todavía no hay pares completos para medir aciertos.', '']), n
    dates = np.array([row['partido'][1] for row,y in pairs])
    y = np.stack([y for row,y in pairs])
    mu = np.array([[row[k] for row,_ in pairs] for k in ('base','c1')], float)
    hit = np.floor(mu+.5) == np.floor(y+.5)
    lines += ['', f'{len(set(dates))} fechas. Diferencias en puntos porcentuales (C1 menos V2).',
              '', '|Grupo|Valores|V2|C1|Diferencia|IC 95 %|',
              '|---|---:|---:|---:|---:|---:|']
    for name,idx in [('Nueve comunes',s.CORE),('Cuatro especialistas',INDICES),
                     *[(LABELS[j],[j]) for j in s.CORE]]:
        ok = hit[:,:,:,list(idx)]
        a,b = ok.mean(axis=(2,3))*100
        lines.append(f'|{name}|{ok[0].size}|{ok[0].sum()} ({a.mean():.2f} %)|'
                     f'{ok[1].sum()} ({b.mean():.2f} %)|{(b-a).mean():+.2f}|{interval(a,b,dates)}|')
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
