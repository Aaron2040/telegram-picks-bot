"""Puntuación de emisiones inmutables. Las métricas no invocan al predictor."""
from statistics import mean
from collections import defaultdict,Counter
from . import registro as r, cuotas as q, politica as pol, capas
import math

def summary(items):
    rows=list(items)
    out={'n':len(rows)}
    for field in ('signo','top1','top3','logloss','rps','confianza_p'):
        a=[i[field] for i in rows if i[field] is not None]
        out[field]=mean(a) if a else None
        if field in ('signo','top1','top3'):out[field+'_aciertos']=sum(a) if a else None
    return out

def group(items,field):
    table=defaultdict(list)
    for x in items:table[x[field]].append(x)
    return {k:summary(group) for k,group in sorted(table.items())}

def account(entries):
    closed=[x for x in entries if 'saldo' in x]
    clv=[x['clv'] for x in closed if x['clv'] is not None]
    return dict(entradas=len(entries),liquidadas=len(closed),aciertos=sum(x['acierto'] for x in closed),
                esperados=sum(x['probabilidad'] for x in closed),saldo=sum(x['saldo'] for x in closed),
                clv=mean(clv) if clv else None,n_clv=len(clv))

def outcome(score):
    h,a=score
    return 0 if h>a else 1 if h==a else 2

def stats(k,lg,day,p,actual,scores=None,original=None):
    if not (len(p)==3 and all(0<=x<=1 for x in p) and abs(sum(p)-1)<1e-6):
        raise ValueError('Probabilidades inválidas en '+k)
    i=outcome(actual)
    fav=p.index(max(p));ll,rps=q.score(p,i)
    options=[(s['local'],s['visita']) for s in scores] if scores is not None else None
    if options is not None and len(set(options[:3]))<3:raise ValueError('Top 3 incompleto')
    return dict(id=k,liga=lg,fecha=day,confianza=capas.level(original or p),
        tramo=f'{min(9,int(max(p)*10))*10}–{min(9,int(max(p)*10))*10+10} %',
        confianza_p=max(p),signo=int(i==fav),logloss=ll,rps=rps,
        top1=int(options[0]==tuple(actual)) if options else None,
        top3=int(tuple(actual) in options[:3]) if options else None)

def report(rows,final,rule,excluded=(),clock=None):
    clock=clock or r.now()
    caps=pol.index(rows);metrics={'H':[],'V2':[],'mercado':[]};papers=[];closes={};warnings=[]
    for k,b in r.wide(rows).items():
        if k in excluded:continue
        lg,day,week,h,a=b['partido']
        if not r.before(r.parse(b['emitido']),b['inicio']) or not b.get('V2_cal') or not r.before(r.parse(b['V2_cal']['emitido']),b['inicio']) or any(b[m]['hasta']>=day for m in ('V2','H')):
            warnings.append('Emisión incompleta o tardía '+k);continue
        closing=pol.last(b,caps[k])
        if clock>=r.parse(b['inicio']):closes[k]=closing
        if k in final and clock<r.parse(b['inicio']):raise ValueError('Resultado anticipado')
        paper=pol.entry(b,caps[k],rule)
        if paper:
            if k in final:paper=pol.settle(paper,outcome(final[k]),closing)
            papers.append(paper)
        if k not in final:continue
        for m in ('H','V2'):
            p=b['V2_cal' if m=='V2' else m]['probabilidad']
            metrics[m].append(stats(k,lg,day,p,final[k],b[m]['marcadores'],b[m]['probabilidad']))
        if closing:metrics['mercado'].append(stats(k,lg,day,pol.market(closing),final[k]))
    common={x['id'] for x in metrics['mercado']}
    return dict(utc=r.iso(clock),politica=rule,globales={m:summary(data) for m,data in metrics.items()},
        mismos_con_cuota={m:summary(x for x in data if x['id'] in common) for m,data in metrics.items()},
        desglose={m:{f:group(data,f) for f in ['liga','confianza','tramo']} for m,data in metrics.items()},
        papel=account(papers),entradas=papers,cierres=closes,detalle=metrics,avisos=warnings)

def fmt(v):
    return '—' if v is None else f'{v:.4f}'

def markdown(rep):
    lines=['# Seguimiento de la jornada','',rep['utc'],'',
        'H corresponde al Híbrido J2. V2 usa el 1X2 calibrado y los marcadores originales. Los guiones indican datos pendientes o métricas que no corresponden.']
    def section(title,table):
        lines.extend(['','## '+title,'','| Grupo | n | 1X2 | Top 1 | Top 3 | Log loss | RPS | Prob. favorita |',
                      '|---|---:|---:|---:|---:|---:|---:|---:|'])
        for name,x in table.items():
            lines.append('| '+name+' | '+str(x['n'])+' | '+' | '.join(fmt(x[k]) for k in ('signo','top1','top3','logloss','rps','confianza_p'))+' |')
    section('Todos los finalizados válidos',rep['globales'])
    section('Comparación sobre los mismos partidos con cuotas',rep['mismos_con_cuota'])
    for m,details in rep['desglose'].items():
        for field,table in details.items():
            if table:section(m+' por '+field,table)
    a=rep['papel']
    lines+=['','## Simulación en papel con bet365','',
        f"{a['entradas']} entradas, {a['liquidadas']} liquidadas y {a['saldo']:.3f} unidades simuladas. CLV medio {fmt(a['clv'])} con {a['n_clv']} actualizaciones de precio.",
        'El CLV compara el precio de entrada con el último precio posterior de la misma casa. El saldo es ficticio.',
        '','## Cobertura y alertas','']+['- '+x for x in rep['avisos']]
    if rep.get('casas'):
        lines+=['','## Cobertura prepartido por liga','','| Liga | Pendientes | Con precios | Con bet365 | Dos o más casas |','|---|---:|---:|---:|---:|']
        for league,x in sorted(rep['casas'].items()):
            lines.append(f"| {league} | {x['pendientes']} | {x['conCuotas']} | {x['conBet365']} | {x['varias']} |")
    if rep.get('suerte'):
        book=rep['suerte']
        lines.extend(['','## Factor suerte','',f"{book['entradas']} entradas separadas con {book['liquidadas']} resultados disponibles."])
        if book['liquidadas']:
            lines.append(f"{book['aciertos']} aciertos frente a {book['esperados']:.3f} esperados. Saldo simulado de {book['saldo']:.3f} unidades.")
    if rep.get('cobertura'):
        lines+=['','## Variables en pendientes','','| Variable | Partidos | Cobertura |','|---|---:|---:|']
        for f,x in rep['cobertura'].items():
            lines.append(f"| {f} | {x['n']}/{x['total']} | {x['porcentaje'] if x['total'] else '—'} % |")
    return '\n'.join(lines)+'\n'
