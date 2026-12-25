"""FC.3. Selector contextual sin acceso a APIs de publicación."""
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict, Counter
from hashlib import sha256
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
P=HERE/'privado'
sys.path.insert(0,str(HERE.parent/'combinado_2627'))
import combinado as fc
from combinado import BASE,KEYS,FACTORS,TOTAL,CORE,read,save,numbers
MIN=100
def verify():
    fc.integrity()
    for name,h in read(P/'fuentes.json').items():
        if sha256((HERE.parent/name).read_bytes()).hexdigest()!=h:raise ValueError(name)
def context(base,signal):
    a,b=base['estimacion']
    # No se leen los datos reales ni se requiere saber si se publicarán tras el partido.
    return np.array([a[0]+b[0],a[0]-b[0],base['probabilidad'][1],a[1]+b[1],
                     a[10]-b[10],a[3]+b[3],*signal],float)
def fit(rows,inputs,gains,support):
    # Modelo de regresión local. Los ejemplos se almacenan sin normalizar.
    features=np.full((len(rows),len(FACTORS),8),np.nan)
    for i,g in enumerate(rows):
        for a,k in enumerate(FACTORS):
            if k in g['features']:features[i,a]=context(inputs[i],g['features'][k])
    if not np.isfinite(features[support.any(2)]).all():raise ValueError('Contexto incompleto')
    return dict(x=features,reward=gains,ok=support.astype(bool),day=np.array([g['day'] for g in rows]),
                lg=np.array([g['lg'] for g in rows]),week=np.array([g['w'] for g in rows]))
def allowed(model,cut,league,week):
    return np.flatnonzero((model['day']<cut)&((model['lg']!=league)|(model['week']<week)))
def local(model,ix,a,target):
    """Retorna ganancias suavizadas por objetivo, soporte y peso efectivo."""
    score=np.zeros(TOTAL);counts=np.zeros(TOTAL,int);masses=np.zeros(TOTAL)
    support=model['ok'][ix,a]
    # Se comparten distancias solo si las filas de entrenamiento son las mismas.
    masks=defaultdict(list)
    for t in range(TOTAL):
        if support[:,t].sum()>=MIN:masks[support[:,t].tobytes()].append(t)
    for cols in masks.values():
        ids=ix[support[:,cols[0]]]
        x=model['x'][ids,a]
        sd=x.std(axis=0)
        distances=np.divide(x-target,sd,out=np.zeros_like(x),where=sd>1e-10)
        w=np.exp(-np.sum(distances**2,axis=1)/8)
        counts[cols]=len(ids)
        masses[cols]=w.sum()
        score[cols]=(w@model['reward'][ids,a][:,cols])/(25+w.sum())
    return score,counts,masses
def route(model,ix,base,candidates,signals):
    ranked=[[] for _ in KEYS]
    for a,k in enumerate(FACTORS):
        if k not in candidates:continue
        x=context(base,signals[k])
        if not np.isfinite(x).all():continue
        score,n,masses=local(model,ix,a,x)
        for t in np.flatnonzero(candidates[k]['valid']&(score>0)&(n>=MIN)):
            if KEYS[t] in ('Amarillas','Expulsiones'):continue
            ranked[t].append((-float(score[t]),-int(n[t]),k,float(masses[t])))
    picked=[min(items) if items else (0,0,BASE,0) for items in ranked]
    forecast=fc.merge(base,candidates,[z[2] for z in picked])
    forecast['soporte']=[-z[1] for z in picked]
    forecast['ventaja_estimada']=[-z[0] for z in picked]
    return forecast
def rolling(rows,base,candidates,model):
    forecasts=[]; trace={}; groups=defaultdict(list)
    for i,g in enumerate(rows):
        key=(g['cut'],g['lg'],g['w'])
        if key not in trace:
            ix=allowed(model,*key)
            prior=model['day'][ix]
            last=str(max(prior)) if len(ix) else None
            assert last is None or last<g['cut']<=g['day']
            trace[key]=(ix,dict(cut=key[0],lg=key[1],week=key[2],n=len(ix),latest=last))
        p=route(model,trace[key][0],base[i],candidates[i],g['features'])
        groups[key].append(tuple(p['fuentes']))
        forecasts.append(p)
    for k,v in groups.items():
        trace[k][1].update(matches=len(v),routes=len(set(v)),main_routes=len({s[:3] for s in v}))
    return forecasts,[e[1] for e in trace.values()]
def persist(model,params):
    # Solo para encuentros posteriores al cierre. No se registra en el bot.
    with (P/'selector.npz').open('xb') as f:np.savez_compressed(f,**model)
    save(P/'parametros.json',numbers(dict(version='FC.3',hasta=str(max(model['day'])),
         factores={k:v['after_close'] for k,v in params.items()},orden=KEYS)))
def predict_future(day,lg,week,base,signals):
    par=read(P/'parametros.json')
    if day<=par['hasta']:raise ValueError('Fecha dentro del entrenamiento')
    with np.load(P/'selector.npz',allow_pickle=False) as z:model=dict(z)
    # Los coeficientes finales FC.1 incluyen el cierre. No sirven para partidos aplazados de jornadas anteriores.
    if np.any((model['lg']==lg)&(model['week']>=week)):raise ValueError('Jornada requiere nuevo corte')
    variants={}
    for k,t in par['factores'].items():
        if k not in signals or t is None:continue
        x=np.asarray(signals[k],float)
        if x.shape!=(2,) or not np.isfinite(x).all():continue
        est=fc.apply(x,np.array(base['estimacion'],float),{**t,'weights':np.array(t['weights'])})
        s,p=fc.scoreline({'mu':[v[0] for v in base['estimacion']],'p':base['probabilidad']},est[:,0])
        variants[k]=dict(estimacion=est,probabilidad=p,marcadores=fc.comp.c.leading(s,3),
                         valid=np.array([True]*3+list((np.array(t['samples'])>=MIN)&np.isfinite(est).all(0))))
    return numbers(route(model,allowed(model,day,lg,week),base,variants,signals))
def coverage(rows,y,base,pred):
    out={}
    for j,k in enumerate(KEYS[:3]):
        ix=[i for i,p in enumerate(pred) if p['fuentes'][j]!=BASE]
        metric={}
        for f in [BASE,*FACTORS]:
            idx=[i for i in ix if pred[i]['fuentes'][j]==f] if f!=BASE else ix
            if not idx:continue
            game_a,game_b=[sum(int(fc.hits(m[i],y[i])[j]) for i in idx) for m in (base,pred)]
            metric['todos' if f==BASE else f]=[len(idx),game_a,game_b]
        out[k]=metric
    return out
def run():
    verify()
    for name,h in read(P/'cierre.json').items():assert sha256((HERE/name).read_bytes()).hexdigest()==h
    if (HERE/'resultados.json').exists():raise SystemExit('Evaluación cerrada')
    rows,y,base,candidates,gains,support,params=fc.load()
    model=fit(rows,base,gains,support)
    preds,log=rolling(rows,base,candidates,model)
    d=[r['day'] for r in rows]
    result=fc.evaluate(rows,y,base,preds,fc.boot(d))
    prev=read(fc.HERE/'resultados.json')['cronologico']
    assert result['metricas']['top3']['antes']==370 and result['conjunto']['v2']==3826
    out=dict(fecha=datetime.now(timezone.utc).isoformat(),n=len(rows),desde=min(d),hasta=max(d),
        fechas=len(set(d)),cortes=len(log),objetivos=KEYS,nombres=fc.TAGS,cronologico=result,anterior=prev,
        cobertura=coverage(rows,y,base,preds),multi=sum(t['matches']>1 for t in log),
        distintas=sum(t['routes']>1 for t in log),distintas_tres=sum(t['main_routes']>1 for t in log))
    verify()
    persist(model,params)
    save(P/'cortes.json',numbers(log))
    save(P/'comparacion.json',numbers([dict(id=r['id'],fecha=r['day'],liga=r['lg'],jornada=r['w'],
       v2=b,cronologico=p,real=r['actual']) for r,b,p in zip(rows,base,preds)]))
    save(HERE/'resultados.json',numbers(out))
    for k,v in result['metricas'].items():
        print(k,v.get('antes'),v.get('despues'),round(v['delta'],7),v['ic95'])
    print('Estadísticas',result['conjunto'],'Filtro',result['filtro'])
if __name__=='__main__':run()
