"""H1/H2 de diagnóstico. Nada de este módulo es importado por el ciclo activo."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace
import json
import math
import os
import sys
import numpy as np
from cobertura import matches, FD, HERE, export

ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT))
from modelo_europa.v2 import goles_zip
from modelo_europa.v2.paso15.capas import calibrated

SIZE=24
I,J=np.indices((SIZE,SIZE))
SIGNS=(np.sign(J-I)+1).ravel()
F=np.array([math.lgamma(x+1) for x in range(SIZE)])
PRIV=HERE/'privado'
LOCK=PRIV/'pesos.json'
OUT=HERE/'evaluacion.json'
# Identidad independiente de los marcadores. Se excluyen los partidos sin remates
# detectados en el inventario antes de entrenar, incluso como antecedentes.
OMIT={('T1','2023-12-19','Istanbulspor'),('B1','2024-09-29','Antwerp'),
      ('D1','2024-12-14','Union Berlin'),('T1','2025-02-09','Galatasaray')}

def utc():
    return datetime.now(timezone.utc).isoformat()

def matrix(mu):
    lp=np.arange(SIZE)*np.log(mu[:,None])-mu[:,None]-F
    exact=np.exp(lp[0,:,None]+lp[1,None,:]).ravel()
    exact=exact/exact.sum()
    p=np.bincount(SIGNS,weights=exact,minlength=3)
    return np.asarray(calibrated(p)),np.argsort(-exact,kind='stable')[:3]

def to_match(x,with_shots):
    stats={}
    if with_shots and x['shots'] is not None:
        stats={'real':[[g,*shots] for g,shots in zip(x['score'],x['shots'])]}
    return SimpleNamespace(day=x['day'],league=x['league'],clubs=x['clubs'],week=0,
                           score=x['score'],panel=stats)

def by_year(rows,year):
    # La primera ronda del CSV no lleva número. Se exige una aparición anterior de cada club.
    events=sorted((x for x in rows if x['year']==year),key=lambda x:x['day'])
    previous=[x for x in rows if x['year']<year]
    models=[goles_zip.Modelo([to_match(x,use) for x in previous],year) for use in (False,True)]
    played=set()
    last={}
    for day,batch in groupby(events,key=lambda x:x['day']):
        games=list(batch)
        for x in games:
            lg,clubs=x['league'],x['clubs']
            if x['pre'] is None or any((lg,k) not in played for k in clubs):continue
            query=SimpleNamespace(day=day,league=lg,clubs=clubs,week=1)
            assert max(last.values())<day
            mu=[m.predict(query,day) for m in models]
            if mu[0] is None:
                assert mu[1] is None
                continue
            p,top=matrix(mu[0])
            q,alt=matrix(mu[1])
            # El resultado y el cierre solo se adjuntan después de generar ambas previsiones.
            yield dict(x=x,p=p,q=q,top=top,alt=alt,hasta=last[lg])
        update=goles_zip.Modelo([to_match(x,True) for x in games],year)
        for model in models:
            for lg,items in update.partidos.items():
                model.partidos[lg].extend(items)
            model.remates.update(update.remates)
            model.cache.clear()
        for x in games:
            last[x['league']]=day
            played.update((x['league'],team) for team in x['clubs'])

def clean(rows):
    kept=[x for x in rows if x['code']!='DNK' and (x['code'],x['day'],x['clubs'][0]) not in OMIT]
    assert len(kept)==9051 and all(x['shots'] is not None for x in kept)
    return kept

def mix(p,market,w):
    return (1-w)*p+w*market

def loss(p,y):
    assert np.isfinite(p).all() and np.allclose(p.sum(1),1,atol=1e-12,rtol=0)
    ll=-np.log(np.maximum(p[np.arange(len(y)),y],1e-15))
    rps=((p[:,0]-(y==0))**2+(p[:,:2].sum(1)-(y<=1))**2)/2
    return np.column_stack([ll,rps])

def arrays(group):
    return (np.stack([a['p'] for a in group]),np.stack([a['q'] for a in group]),
            np.stack([a['x']['pre'] for a in group]),np.array([a['x']['sign'] for a in group]))

def fit(group):
    assert max(a['x']['year'] for a in group)<2025
    p,q,market,y=arrays(group)
    params={}
    for name,prob in [('H1',p),('H2',q)]:
        costs=[float(loss(mix(prob,market,i/100),y)[:,0].mean()) for i in range(101)]
        w=int(np.argmin(costs))
        params[name]=dict(peso=w/100,perdida=costs[w],sin_mercado=costs[0],mercado=costs[-1])
    return params

def inputs_digest():
    files=[*sorted(FD.rglob('*.csv')),Path(__file__),HERE/'cobertura.py',HERE/'descarga_fd.py',
           Path(goles_zip.__file__),HERE.parent/'capas.py']
    return {str(f.relative_to(ROOT)):sha256(f.read_bytes()).hexdigest() for f in files}

def seal(path,data):
    with path.open('x',encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.flush()
        os.fsync(f.fileno())

def train():
    if LOCK.exists() or OUT.exists():raise SystemExit('Ya hay un diseño bloqueado')
    rows=clean(matches())
    development=[]
    for year in (2023,2024):
        sub=list(by_year(rows,year))
        print(year,len(sub),flush=True)
        if year==2023:assert all(np.array_equal(a['p'],a['q']) for a in sub)
        development+=sub
    params=fit(development)
    PRIV.mkdir(exist_ok=True)
    seal(LOCK,dict(utc=utc(),params=params,n=len(development),por_temporada=Counter(a['x']['year'] for a in development),
                   inputs=inputs_digest()))
    print(params,flush=True)

def interval(values,days,reps=5000):
    # Cada remuestreo selecciona fechas completas, conservando las parejas y tamaños diarios.
    dates,ind=np.unique(np.asarray(days),return_inverse=True)
    count=np.bincount(ind)
    totals=np.zeros((len(dates),values.shape[1]))
    np.add.at(totals,ind,values)
    rng=np.random.default_rng(2627)
    draws=rng.multinomial(len(dates),np.ones(len(dates))/len(dates),size=reps)
    means=(draws@totals)/(draws@count)[:,None]
    lower,upper=np.percentile(means,[2.5,97.5],axis=0)
    return np.column_stack((values.mean(0),lower,upper)).tolist()

def measure(group,params,reps=5000):
    p,q,market,y=arrays(group)
    dates=[a['x']['day'] for a in group]
    verdict=np.array([a['x']['score'][0]*SIZE+a['x']['score'][1] for a in group])
    assert all(max(a['x']['score'])<SIZE for a in group)
    rates={'V2r':p,'Mercado':market,'H1':mix(p,market,params['H1']['peso']),
           'V2r_remates':q,'H2':mix(q,market,params['H2']['peso'])}
    assert all(a['x']['close'] is not None for a in group)
    rates['Cierre']=np.stack([a['x']['close'] for a in group])
    block={model:loss(value,y) for model,value in rates.items()}
    sign={m:int((prob.argmax(1)==y).sum()) for m,prob in rates.items()}
    combos=[('H1','V2r'),('H1','Mercado'),('V2r_remates','V2r'),('H2','H1'),('H2','Mercado'),('H2','V2r_remates'),('Cierre','Mercado')]
    for a,b in combos:
        block[a+'-'+b]=block[a]-block[b]
    scores={}
    for m,key in [('V2r','top'),('V2r_remates','alt')]:
        top=np.stack([a[key] for a in group])==verdict[:,None]
        scores[m]=np.column_stack([top[:,0],top.any(1)]).astype(float)
    counts={m:[int(n) for n in v.sum(0)] for m,v in scores.items()}
    scores['V2r_remates-V2r']=scores['V2r_remates']-scores['V2r']
    ci=interval(np.column_stack([*block.values(),*scores.values()]),dates,reps)
    def pack(obj,k,fields):
        return {name:dict(zip(fields,ci[k+2*i:k+2*i+2])) for i,name in enumerate(obj)}
    return dict(n=len(group),fechas=len(set(dates)),primera=min(dates),ultima=max(dates),
                aciertos1x2=sign,marcadores=counts,metricas=pack(block,0,['ll','rps']),
                cobertura=pack(scores,2*len(block),['top1','top3']))

def evaluate():
    lock=json.loads(LOCK.read_bytes())
    if lock['inputs']!=inputs_digest():raise SystemExit('Fuentes o código distintos a los bloqueados')
    if OUT.exists():raise SystemExit('El bloque de evaluación ya está cerrado')
    rows=clean(matches())
    seal(PRIV/'inicio_prueba.json',dict(utc=utc(),huella=sha256(LOCK.read_bytes()).hexdigest()))
    group=list(by_year(rows,2025))
    assert all(a['hasta']<a['x']['day'] and a['x']['year']==2025 for a in group)
    result=measure(group,lock['params'])
    # Guardar estadísticas de evaluación y las previsiones para auditoría privada.
    trace=[]
    for a in group:
        x=a['x']
        trace.append(dict(liga=x['league'],dia=x['day'],hasta=a['hasta'],clubes=x['clubs'],goles=x['score'],
            motor=a['p'].tolist(),historico=a['q'].tolist(),mercado=x['pre'].tolist(),cierre=x['close'].tolist(),
            principales=a['top'].tolist(),principales_h2=a['alt'].tolist()))
    seal(PRIV/'auditoria.json',trace)
    leagues={}
    for code in sorted({a['x']['code'] for a in group}):
        subset=[a for a in group if a['x']['code']==code]
        leagues[subset[0]['x']['league']]=measure(subset,lock['params'])
    seal(OUT,dict(utc=utc(),pesos=lock['params'],desarrollo=lock['por_temporada'],test=result,ligas=leagues))
    print('Cierre de la prueba',result['n'],result['fechas'],result['marcadores'],result['aciertos1x2'])
    for k,stat in result['metricas'].items():
        print(k,*[[round(x,6) for x in arr] for arr in stat.values()])

if __name__=='__main__':
    if sys.argv[1:]==['seleccionar']:train()
    elif sys.argv[1:]==['evaluar']:evaluate()
    else:raise SystemExit('Usa seleccionar o evaluar. Cada fase se permite una vez.')
