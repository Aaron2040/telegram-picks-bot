"""Construcción temporal por día y control de soporte sin puntuar."""
from collections import defaultdict
from itertools import groupby
import json
from . import datos as d

BASE = ['descanso','sede','acciones']
HISTORY = tuple(d.METRICS)
TARGETS = ('goles', *HISTORY, 'posesion')
OUT = d.src.HERE/'entrega'/'fase0b'


def earlier(seq, day):
    return [(p,i,(day-p['day']).days) for p,i in reversed(seq)
            if 1<=(day-p['day']).days<=365]


def averages(seq, k, minimum):
    vals = [(p['actual'][k][i],p['actual'][k][1-i]) for p,i,_ in seq if k in p['actual']]
    if len(vals)>=minimum:
        return [sum(col)/len(vals) for col in zip(*vals)]


def club(seq, side):
    out = {}
    if seq and seq[0][2]<=60:
        out['descanso'] = [seq[0][2]]
    venue = averages([t for t in seq if t[1]==side],'goles',3)
    if venue:
        out['sede'] = venue
    actions = [averages(seq[:5],k,3) for k in HISTORY]
    if all(actions):
        out['acciones'] = sum(actions,[])
    # Solo para auditar cobertura potencial. Sin hora previa probada no se usa en X1b.
    prior = [p for p in seq if p[2]>=31][:5]
    ok = [(p['chance'],i) for p,i,_ in prior if 'chance' in p]
    if len(ok)>=3:
        shots = [sum(z[2+abs(i-j)] for z,i in ok) for j in (0,1)]
        if min(shots)>0:
            out['ocasiones'] = [sum(z[abs(i-j)] for z,i in ok)/shots[j] for j in (0,1)]
    return out


def prepare(rows):
    memory = defaultdict(list)
    for day,group in groupby(rows,key=lambda g:g['day']):
        now = list(group)
        for g in now:
            pair = [club(earlier(memory[g['lg'],team],day),side) for side,team in enumerate(g['teams'])]
            g['features'] = {k:[a[k] for a in pair] for k in sorted(pair[0].keys() & pair[1].keys())}
            g['features']['carga'] = [[n] for n in g['carga']]
        for g in now:
            for side,team in enumerate(g['teams']):
                memory[g['lg'],team].append((g,side))


def supported(rows, condition, leagues=None):
    leagues = sorted(d.src.CODES if leagues is None else leagues)
    if not leagues:
        return dict(ligas=[],global_ok=False,detalle={})
    detail = {}
    valid = set(leagues)
    for y in d.YEARS:
        report = {}
        for lg in leagues:
            games = [g for g in rows if g['lg']==lg and g['y']==y]
            n = sum(bool(condition(g)) for g in games)
            report[lg] = [n,len(games)]
            if n<100 or 10*n<7*len(games):
                valid.discard(lg)
        report['total'] = list(map(sum,zip(*report.values())))
        detail[str(y)] = report
    ok = all(b['total'][1] and 5*b['total'][0]>=4*b['total'][1] for b in detail.values())
    return dict(ligas=sorted(valid) if ok else [],global_ok=bool(ok),detalle=detail)


def usable(g, key, blocks):
    return key in g['actual'] and all(b in g['features'] for b in blocks)


def audit():
    rows = d.domestic()
    d.chances(rows)
    schedule = d.european(rows)
    prepare(rows)
    support = {k:supported(rows,lambda g:k in g['features']) for k in BASE+['carga','ocasiones']}
    labels = {k:supported(rows,lambda g:k in g['actual']) for k in TARGETS}
    routes = {}
    for k in TARGETS:
        pool = set(labels[k]['ligas'])
        blocks = [b for b in BASE if support[b]['ligas']]
        attempts = []
        while blocks:
            leagues = pool.intersection(*(support[b]['ligas'] for b in blocks))
            combo = supported(rows,lambda g:usable(g,k,blocks),leagues)
            attempts.append(dict(bloques=blocks[:],**combo))
            if combo['ligas']:
                break
            blocks.remove(min(blocks,key=lambda b:min(n/t for n,t in
                          [yr['total'] for yr in support[b]['detalle'].values()])))
        if not blocks:
            raise ValueError('No hay bloque admisible para '+k)
        extra = blocks+['carga']
        eligible = sorted(set(combo['ligas']).intersection(support['carga']['ligas']))
        btest = supported(rows,lambda g:usable(g,k,extra),eligible)
        if btest['ligas']!=combo['ligas']:
            raise ValueError('Revisar cobertura de X1b')
        routes[k] = dict(nucleo=sorted(pool),ligas=combo['ligas'],X1a=blocks,X1b=extra,
                         intentos=attempts,control_b=btest)
    counts = {str(y):sum(any(g['carga']) for g in rows if g['y']==y) for y in d.YEARS}
    return rows,dict(calendarios=schedule,con_carga=counts,soporte=support,objetivos=labels,rutas=routes,
                     ocasiones_disponibilidad_fechada=0)


if __name__=='__main__':
    _, meta = audit()
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'cobertura.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
