"""Inventario X1. No construye vectores de entrenamiento ni predice resultados."""
import csv
from datetime import date
from collections import Counter, defaultdict
import json
import platform
from pathlib import Path

if __package__:
    from . import fuentes as src
else:
    import fuentes as src

FACTORS = {
    'arbitro': 'Árbitro anunciado', 'duelos': 'Duelo directo en 365 días',
    'decisivo': 'Partido decisivo', 'clasico': 'Clásico',
    'sede': 'Ataque y defensa por localía', 'corners': 'Historial de córners',
    'faltas': 'Historial de faltas', 'amarillas': 'Historial de amarillas',
    'expulsiones': 'Historial de expulsiones', 'remates': 'Historial de remates',
    'arco': 'Historial de tiros al arco', 'bajas': 'Partes de bajas de ambos',
    'nominal': 'Bajas nominativas de ambos', 'once': 'Once oficial anunciado',
    'once_previo': 'Once del encuentro anterior', 'estilo': 'Estilo observado',
    'descanso': 'Descanso en liga', 'descanso_total': 'Descanso entre competiciones',
    'distancia': 'Distancia de viaje', 'clima': 'Clima previsto', 'altura': 'Altitud del estadio',
    'dt': 'Cambio de DT'
}
STRICT = {'arbitro','decisivo','clasico','once','dt'}
TARGETS = dict(zip(src.STATS, ['Goles','Remates','Remates al arco','Córners','Faltas','Amarillas',
                              'Expulsiones','Fueras de juego','Remates bloqueados','Paradas',
                              'Posesión','Saques de banda']))
TARGETS.update(signo='1X2', marcador='Marcador exacto')
HISTORY = ('corners','faltas','amarillas','expulsiones','remates','arco')
ADDITIONAL = {'acta_xi':'Dos onces en acta final', 'acta_ref':'Árbitro en el acta final'}
SAMPLES = ['2023/24','2024/25','2025/26','2026/27','2026/27 J2+']


def previous(match, seq):
    day = date.fromisoformat(match['key'][1])
    prior = []
    for g in reversed(seq):
        lag = (day-date.fromisoformat(g['key'][1])).days
        if lag > 365:
            break
        if lag < 1:
            continue
        if match['year']==g['year'] and match['week'] is not None and g['week'] >= match['week']:
            continue
        prior.append((g, lag))
    return prior


def factors(g, memory):
    code,day,h,a = g['key']
    home, away = [previous(g, memory.get((code,t),[])) for t in (h,a)]
    flags = set()
    if any(set(m['key'][2:])=={h,a} for m,_ in home):
        flags.add('duelos')
    if all(sum(m['key'][i]==team and 'goles' in m['fields'] for m,_ in seq) >= 3
           for i, team, seq in [(2,h,home),(3,a,away)]):
        flags.add('sede')
    for name in (*HISTORY, 'estilo'):
        required = {'remates','posesion','arco'} if name=='estilo' else {name}
        if all(sum(required <= m['fields'] for m,_ in seq[:5]) >= 3 for seq in (home,away)):
            flags.add(name)
    if home and away:
        if max(home[0][1],away[0][1]) <= 60:
            flags.add('descanso')
        if home[0][0]['xi'] and away[0][0]['xi']:
            flags.add('once_previo')
    if g['reports']:
        flags.add('bajas')
    if g['names']:
        flags.add('nominal')
    return flags


def scan(rows):
    if any(a['key'][1]>b['key'][1] for a,b in zip(rows,rows[1:])):
        raise ValueError('Se requiere orden temporal')
    memory = defaultdict(list)
    for g in rows:
        g['factor'] = factors(g,memory)
        g['objetivo'] = g['fields'] | ({'signo','marcador'} if 'goles' in g['fields'] else set())
        g['acta'] = {s for s,ok in [('acta_xi',g['xi']),('acta_ref',g['ref'])] if ok}
        for team in g['key'][2:]:
            memory[g['key'][0],team].append(g)


def subset(rows, sample):
    return [g for g in rows if g['year']==int(sample[:4]) and
            (not sample.endswith('+') or g['week'] >= 2)]


def summarize(rows):
    result = {'n':len(rows)}
    for group, labels in [('factor',FACTORS),('objetivo',TARGETS),('acta',ADDITIONAL)]:
        counts = Counter(name for r in rows for name in r[group])
        result[group] = {k:{'n':counts[k], 'pct':round(100*counts[k]/len(rows),4) if rows else None}
                         for k in labels}
    return result


def gate(group, field, summary):
    total_min, league_min = (95,90) if group=='factor' and field in STRICT else (80,70)
    good = [lg for lg, data in summary['ligas'].items()
            if data[group][field]['n'] >= 100 and
            data[group][field]['n']*100 >= league_min*data['n']]
    total = summary['total']
    return dict(min_global=total_min, min_liga=league_min, ligas_sobre_minimo=good,
                global_suficiente=bool(total['n']) and total[group][field]['n']*100 >= total_min*total['n'])


def run():
    src.FILES.clear()
    rows, audit = src.observations()
    scan(rows)
    tables = {}
    aggregate = []
    for sample in SAMPLES:
        chosen = subset(rows,sample)
        lanes = {lg:summarize([g for g in chosen if g['key'][0]==c]) for c,lg in src.LEAGUE.items()}
        total = summarize(chosen)
        if not all(b['n'] for b in lanes.values()):
            raise ValueError('Falta una competición')
        block = tables[sample] = {'total':total, 'ligas':lanes}
        block['umbrales'] = {kind:{field:gate(kind,field,block) for field in labels}
                             for kind,labels in [('factor',FACTORS),('objetivo',TARGETS)]}
        for lg, info in [('Total',total),*lanes.items()]:
            for kind, labels in [('factor',FACTORS),('objetivo',TARGETS),('acta',ADDITIONAL)]:
                for field, label in labels.items():
                    value = info[kind][field]
                    aggregate.append([sample,lg,kind,label,info['n'],value['n'],info['n']-value['n'],value['pct']])
    if [s['total']['n'] for s in tables.values()] != [3249,3208,3173,1410,1320]:
        raise ValueError('Ha cambiado el inventario. Revisar el corte antes de reemplazarlo.')
    doc = dict(corte=src.FREEZE, python=platform.python_version(), fase=0, entrenamiento=False,
               controles=audit, tablas=tables, fuentes_sha256=src.FILES)
    return doc,aggregate


def save(dest):
    dest.mkdir(exist_ok=True,parents=True)
    doc, lines = run()
    (dest/'resumen.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2,
                                   allow_nan=False)+'\n',encoding='utf8',newline='\n')
    with (dest/'cobertura.csv').open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['universo','liga','tipo','campo','partidos','documentados','sin_evidencia','porcentaje'])
        writer.writerows(lines)
    print('Censo por muestra', {s:b['total']['n'] for s,b in doc['tablas'].items()})
    return doc


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--salida',type=Path,default=src.HERE/'revision_local')
    save(parser.parse_args().salida)
