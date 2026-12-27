"""Auditoría local de solo lectura de las previsiones. Sin ajustes ni emisiones."""
from collections import defaultdict
from math import floor
from statistics import mean

from . import registro as r, diario as d, corte_sellados as c
from .corte_sellados import x5, read, check

CORE=(0,1,2,3,4,7,8,9,10)
HOME=r.REG.parent
OUT=HOME/'COMPARATIVA.md'


def archive(now):
    base,rivals=x5.paired()
    valid=defaultdict(dict)
    def add(tag,key,pred,issued,game=None,start=None):
        b=base[key]
        check(key not in valid[tag] and (game is None or list(game)==b['partido'])
              and (not start or r.parse(start)==r.parse(b['inicio'])), 'Identidad o duplicado')
        check(r.parse(issued)<=now and r.parse(issued)<r.parse(b['inicio'])
              and (not pred.get('hasta') or pred['hasta']<b['partido'][1]), 'Previsión tardía')
        pred=dict(pred)
        if 'top' in pred:
            pred['marcadores']=[dict(local=a,visita=b) for a,b in pred['top']]
        if 'estimacion' not in pred:
            pred['estimacion']=[[g] for g in pred.get('goles',pred.get('medias',()))] or [[],[]]
        valid[tag][key]=pred

    for k,b in base.items():
        if b.get('V2_cal'):
            cal=b['V2_cal']
            check(r.parse(b['emitido'])<=r.parse(cal['emitido']), 'Orden V2')
            add('V2',k,dict(b['V2'],probabilidad=cal['probabilidad']),cal['emitido'])
        if k in rivals:
            q=rivals[k]
            add('R1.1',k,q['panel'],q['emitido'],q['partido'],q['inicio'])
        if b.get('H'):
            add('Híbrido J2',k,b['H'],b['emitido'])
        for field,tag in [('H_habitual','Híbrido habitual'),('V2_goles_ensayo','V2 factor'),('V2_matriz','V2 matriz')]:
            if b.get(field):
                add(tag,k,b[field],b[field]['emitido'])

    quotes=defaultdict(list)
    for path in (x5.M1/'lotes').glob('*.json'):
        for q in read(path)['filas']:
            check(q['lote']==path.stem, 'Lote M1 inválido')
            quotes[tuple(q['partido'])].append(q)
    for k,b in base.items():
        opts=quotes[tuple(b['partido'])]
        m,late=c.market(opts,b)
        if m:
            q=next(row for row in opts if row.get('M1') is m)
            add('M1',k,dict(m,desfasado=late),q['emitido'],q['partido'],q['inicio'])
    x5.audit(read(x5.SEAL))
    for path in x5.BOOK.glob('*.json'):
        for q in read(path):
            add('X5.1',q['id'],q['prediccion'],q['emitido'],q['partido'],q['inicio'])
    for k,item in d.known().items():
        rec=item['modelos'].get('X5.2')
        if rec:
            add('X5.2',k,rec['p'],rec['utc'],item['partido'],item['inicio'])
    for p in (HOME/'x6.1').glob('lote-*.json'):
        rows=read(p)
        check(p.stem=='lote-'+x5.proof(rows),'Huella X6.1')
        for row in rows:
            for key in ('V2','H'):
                add('X6.1 '+key,row['id'],row[key],row['utc'],row['partido'],row['inicio'])
    for p in (HOME/'x73c/lotes').glob('*.json'):
        rows=read(p)
        check(p.stem==x5.proof(rows),'Huella C1')
        for row in rows:
            k=row['id']
            check(row['version']=='X7.3-C1' and row['base'][0][:10]==base[k]['V2']['estimacion'][0]
                  and row['base'][1][:10]==base[k]['V2']['estimacion'][1]
                  and row['compartido']['probabilidad']==valid['V2'][k]['probabilidad']
                  and row['compartido']['top3']==base[k]['V2']['marcadores'][:3], 'Otra referencia')
            add('X7.3-C1',k,dict(estimacion=row['c1'],marcadores=row['compartido']['top3'],
                 probabilidad=row['compartido']['probabilidad']),row['emitido'],row['partido'],row['inicio'])
            valid['V2'][k]['estimacion']=row['base']
    return base,valid

def possession(base,v2,finals):
    # El sello habitual tiene diez campos. Solo añadir posesión de una entrega
    # archivada antes del inicio y con la misma previsión y fecha de corte.
    missing={k for k in finals if k in v2 and len(v2[k]['estimacion'][0])==10}
    for path in r.lotes():
        if not missing:
            break
        if not (path/'actualizacion.json').is_file():
            continue
        utc=r.parse(read(path/'actualizacion.json')['utc'])
        panel=read(path/'v2.json')
        forecasts={r.gid(z):z for z in panel['juegos'].values()}
        for z in panel['extras'].values():
            k=r.gid(z)
            if k not in missing or k not in forecasts or utc>=r.parse(base[k]['inicio']):
                continue
            v=forecasts[k]
            if any(v[f]!=base[k]['V2'][f] for f in ['hasta','estimacion','probabilidad']):
                continue
            fields=[z.get(f) or {} for f in ('posesion','bandas')]
            if not fields[0].get('previsto') or fields[0].get('real') is not None:
                continue
            v2[k]['estimacion']=[list(a)+[(field.get('previsto') or [None,None])[i]
                                  for field in fields] for i,a in enumerate(v2[k]['estimacion'])]
            missing.remove(k)


def summary(pred, finals, keys, other):
    scores=[c.score('genérico',pred[k],finals[k]['stats']) for k in keys]
    details=defaultdict(list)
    for k in keys:
        for a,b,y in zip(pred[k]['estimacion'],other[k]['estimacion'],finals[k]['stats'],strict=True):
            for i,(x,t,obs) in enumerate(zip(a,b,y)):
                if x is not None and t is not None and obs is not None:
                    details[i].append((int(floor(x+.5)==floor(obs+.5)),abs(x-obs)))
    counts=[sum(v[f] for v in scores) for f in ('sign','top1','top3')]
    metrics=[mean(v[f] for v in scores) for f in ('loss','rps')]
    common=[x for j in CORE for x in details.get(j,[])]
    total=sum(hit for hit,err in common)
    actions=[err for j in CORE if j!=10 for _,err in details.get(j,[])]
    mae=mean(actions) if actions else None
    detail={j:(sum(hit for hit,err in values),len(values),mean(err for _,err in values))
            for j,values in details.items() if values}
    return counts,metrics,(total,len(common)),mae,detail


def fmt(result):
    n,ll,h,mae,detail=result
    return ' | '.join([*map(str,n),f'{h[0]}/{h[1]}' if h[1] else '—',
                       f'{mae:.3f}' if mae is not None else '—',f'{ll[0]:.4f}',f'{ll[1]:.4f}'])


def render(base,valid,finals,now):
    v2=valid['V2']
    check(all(k in base and r.parse(base[k]['inicio'])==r.parse(v['start'])<r.parse(v['checked'])<=now
              for k,v in finals.items()),'Partido o fecha sin confirmar')
    check(len({v['event'] for v in finals.values()})==len(finals),'Final duplicado')
    dates=sorted({base[k]['partido'][1] for k in finals})
    out=['# Seguimiento de previsiones selladas', '', 'Corte UTC '+r.iso(now),'',
         'La unidad es un equipo en una estadística. Acierto exacto por redondeo con mitades hacia arriba. '
         'El MAE usa medias sin redondear. Cada fila y su referencia comparten partidos y campos disponibles.',
         '', 'La columna de aciertos usa goles, remates, tiros al arco, córners, faltas, fueras de juego, '
         'bloqueados, paradas y posesión según cobertura. El MAE de acciones excluye la posesión, medida aparte en puntos porcentuales. '
         'Tarjetas y bandas se desglosan aparte. Un guion indica que no hay medición.',
         '', 'C1 conserva 1X2 y marcadores de V2. R1.1 y M1 solo ofrecen goles como cantidad por equipo. '
         'X5.1 está pausado, X5.2 es de papel y X6.1 carece de historial 2025/26. Las variantes antiguas son diagnósticos. '
         'Los tamaños de muestra todavía son insuficientes para decidir.', '',
         '## Cobertura acumulada','', '| Modelo | Sellados | Finales | Futuro | Sin final tras el inicio |',
         '|---|---:|---:|---:|---:|']
    names=['V2','R1.1','M1','X7.3-C1','Híbrido J2','X5.1','X5.2','X6.1 V2','X6.1 H',
           'Híbrido habitual','V2 factor','V2 matriz']
    for tag in names:
        pred=valid[tag]
        left=pred.keys()-finals.keys()
        future=sum(r.parse(base[k]['inicio'])>now for k in left)
        out.append(f'| {tag} | {len(pred)} | {len(pred)-len(left)} | {future} | {len(left)-future} |')
    for date in [None,*dates]:
        cohort=sorted(k for k in finals if date is None or base[k]['partido'][1]==date)
        title=date or 'Acumulado'
        out+=['','## '+title,'','| Modelo | n | 1X2 | Principal | Top 3 | Estadísticas | MAE acciones | Log loss | RPS |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        details=[]
        for tag in names:
            pred=valid[tag]
            keys=[k for k in cohort if k in pred and k in v2]
            if not keys:
                continue
            a=summary(pred,finals,keys,v2)
            b=summary(v2,finals,keys,pred)
            out.append(f'| {tag} | {len(keys)} | {fmt(a)} |')
            if tag!='V2':
                out.append(f'| V2 vs {tag} | {len(keys)} | {fmt(b)} |')
            for j,(h,n,err) in a[-1].items():
                h0,n0,err0=b[-1][j]
                check(n==n0,'Muestra desigual')
                details.append(f'| {tag} | {c.LABELS[j]} | {h}/{n} | {h0}/{n} | {err:.3f} | {err0:.3f} |')
        out+=['','### Cobertura por partido','',
              '| Partido | Resultado | Sin sello entre los modelos de referencia | Datos ausentes de ESPN |',
              '|---|---|---|---|']
        for k in sorted(cohort,key=lambda k:base[k]['inicio']):
            fixture=base[k]['partido']
            stats=finals[k]['stats']
            missing=', '.join(tag for tag in names[:9] if k not in valid[tag]) or '—'
            gaps=', '.join(label for j,label in enumerate(c.LABELS) if any(t[j] is None for t in stats)) or '—'
            out.append(f"| {fixture[1]} {fixture[3]} – {fixture[4]} | {stats[0][0]}–{stats[1][0]} | {missing} | {gaps} |")
        out+=['','### Desglose por variable','',
              '| Modelo | Variable | Aciertos | Aciertos V2 | MAE | MAE V2 |','|---|---|---:|---:|---:|---:|',*details]
    out+=['','## Alcance','',
          'M1 se limita a capturas válidas de ambos mercados. '
          f"Hay {sum(bool(p.get('desfasado')) for p in valid['M1'].values())} sellos M1 con captura desfasada respecto de V2. "
          'X5.1 depende de M1. X5.2 solo se contabiliza si existe su propio sello en la ventana diaria. '
          'Los modelos que empezaron después de un encuentro no se reconstruyen para ese encuentro. '
          'Los datos que faltan se excluyen sin sustituirlos por cero. Se conserva el protocolo de los 300 pares.', '']
    return '\n'.join(out)


def main():
    now=r.now()
    base,valid=archive(now)
    finals=read(c.CACHE)
    possession(base,valid['V2'],finals)
    report=render(base,valid,finals,now)
    c.atomic(OUT,report)
    print('Comparativa local',len(finals),'finales')


if __name__=='__main__':
    main()
