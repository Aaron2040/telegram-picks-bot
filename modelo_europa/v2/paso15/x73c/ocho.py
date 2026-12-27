"""Compare only the 25 pre-registered differences from the first eight C1 seals."""
from collections import Counter
from datetime import timedelta
from math import floor, fsum, isclose, isfinite

from .. import registro as r, corte_sellados as espn, finales_panel
from ..auto.avisos import send
from ..corte_sellados import check, read, x5

HOME = r.REG.parent/'x73c'
FIELDS = {4:'Faltas', 7:'Fueras de juego', 9:'Paradas', 10:'Posesión'}
EXPECTED = {4:7, 7:4, 9:6, 10:8}


def rounded(x):
    check(isfinite(x) and x >= 0, 'Valor inválido')
    return floor(x+.5)


def cohort(home):
    rule = read(home/'criterio.json')
    check(read(home/'control_estadistico.json')['criterio']==x5.proof(rule), 'Protocolo modificado')
    rows = {}
    for digest in rule['lotes_c1']:
        batch = read(home/'lotes'/(digest+'.json'))
        check(x5.proof(batch)==digest, 'Lote alterado')
        for z in batch:
            key = z['id']
            check(key not in rows and z['version']=='X7.3-C1' and
                  r.parse(z['v2_utc']) <= r.parse(z['emitido']) < r.parse(rule['utc']) <
                  r.parse(z['inicio']), 'Duplicado o sello fuera de plazo')
            rows[key] = z
    check(len(rows)==rule['sellos']==8, 'Se esperaban ocho partidos')
    return rows


def differences(rows):
    items = []
    for k,z in rows.items():
        for side in (0,1):
            for j in FIELDS:
                a,b = z['base'][side][j],z['c1'][side][j]
                if rounded(a)!=rounded(b):
                    items.append((k,side,j,a,b))
    check(Counter(t[2] for t in items)==EXPECTED, 'Cambió el conjunto de diferencias')
    return items


def complete(z,entry,now):
    if not entry or not entry.get('event'):
        return False
    start = r.parse(z['inicio'])
    if not (start == r.parse(entry['start']) < r.parse(entry['checked']) <= now):
        return False
    stats = entry.get('stats') or []
    if len(stats)!=2 or any(len(side)<=10 for side in stats):
        return False
    if any(side[j] is None or not isfinite(side[j]) or side[j]<0 for side in stats for j in FIELDS):
        return False
    return abs(stats[0][10]+stats[1][10]-100)<.6


def finals(rows,now):
    # Both caches use the same ESPN validation of teams, kickoff and full-time status.
    panel = read(finales_panel.STORE) if finales_panel.STORE.exists() else {}
    cache = read(espn.CACHE) if espn.CACHE.exists() else {}
    found, missing = {}, {}
    for k,z in rows.items():
        game = panel.get('rows',{}).get(k)
        if game:
            game = dict(game,checked=panel['utc'])
        valid = [v for v in (game,cache.get(k)) if complete(z,v,now)]
        if valid:
            check(len({str(v['event']) for v in valid})==1, 'Actas incompatibles')
            found[k] = max(valid,key=lambda v:r.parse(v['checked']))
        else:
            lg,_,_,a,b = z['partido']
            missing[lg,r.parse(z['inicio']),a,b] = (k,None,None)
    if missing:
        for k,entry in espn.finals(missing,now,{}).items():
            if complete(rows[k],entry,now):
                found[k] = entry
    check(len({str(v['event']) for v in found.values()})==len(found), 'Acta repetida')
    return found


def winner(a,b,smaller=False):
    if isclose(a,b,abs_tol=1e-12,rel_tol=0):
        return 'empate'
    return 'V2' if (a<b if smaller else a>b) else 'C1'


def compare(items,found):
    scores = {}
    for j in FIELDS:
        selected = [(a,b,found[k]['stats'][side][j]) for k,side,index,a,b in items if index==j]
        hits = [sum(rounded(t[i])==rounded(t[2]) for t in selected) for i in (0,1)]
        errors = [fsum(abs(t[i]-t[2]) for t in selected)/len(selected) for i in (0,1)]
        scores[j] = (len(selected),hits,errors)
    return scores


def message(scores):
    totals = [sum(h[i] for _,h,_ in scores.values()) for i in (0,1)]
    lines = ['X7.3-C1 frente a V2 | 8 partidos finalizados',
             'Solo las 25 predicciones que diferían al redondear.',
             f'Aciertos totales de V2 {totals[0]}/25 y C1 {totals[1]}/25. '
             f'Más aciertos — {winner(*totals)}.']
    for j,(n,h,e) in scores.items():
        unit = ' pp' if j==10 else ''
        digits = 5 if round(e[0],3)==round(e[1],3) else 3
        lines.extend(['',FIELDS[j],
                      f'Aciertos V2 {h[0]}/{n} y C1 {h[1]}/{n} — {winner(*h)}',
                      f'Error medio V2 {e[0]:.{digits}f}{unit} y C1 {e[1]:.{digits}f}{unit}'
                      f' — menor error para {winner(*e,smaller=True)}' if not isclose(*e,abs_tol=1e-12,rel_tol=0) else
                      f'Error medio V2 y C1 {e[0]:.{digits}f}{unit} — empate'])
    lines += ['', 'Error absoluto medio sobre las previsiones sin redondear. '
              'Posesión en puntos porcentuales. Esta comparación parcial no decide la prueba de 300 partidos.']
    return '\n'.join(lines)


def run(home=HOME,clock=r.now,fetch=finals,notify=send):
    folder = home/'primeros_ocho'
    with r.lock(folder/'control'):
        sent = folder/'notificado.json'
        if sent.exists():
            return 'ya notificado'
        rows = cohort(home)
        items = differences(rows)
        now = clock()
        last = max(r.parse(z['inicio']) for z in rows.values())
        if now < last+timedelta(minutes=90):
            return '8 sellos, 25 diferencias, pendientes de cierre'
        report = folder/'resultado.json'
        if not report.exists():
            found = fetch(rows,now)
            if (set(found)!=set(rows) or not all(complete(z,found.get(k),now) for k,z in rows.items())
                    or len({str(v['event']) for v in found.values()})!=len(rows)):
                return 'faltan actas completas'
            scores = compare(items,found)
            doc = dict(utc=r.iso(now),origen=x5.proof(rows),actas=x5.proof(found),
                       resumen=scores,mensaje=message(scores))
            x5.write_once(report,doc)
        doc = read(report)
        check(doc['origen']==x5.proof(rows),'Los sellos han cambiado')
        espn.atomic(folder/'COMPARACION.md',doc['mensaje'].replace('\n','  \n')+'\n')
        notify(doc['mensaje'])
        x5.write_once(sent,dict(utc=r.iso(clock()),informe=x5.proof(doc)))
        return 'notificado al administrador'


if __name__=='__main__':
    try:
        print(run())
    except Exception as exc:
        # No revelar la URL del bot ante errores HTTP.
        print('Reintentar comparación de los ocho partidos',type(exc).__name__)
        raise SystemExit(1)
