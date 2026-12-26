"""X6.2. Congelado antes de comparar. Nunca entrena sobre una etiqueta de 2025/26."""
import csv
import json
import math
import ast
from types import SimpleNamespace
from collections import defaultdict
import numpy as np
from .cobertura import HERE, current, history, r, m
from ..x6 import comparar as ref

def rates():
    src=r.MOD/'v2/paso13/resultados/modelos.npz'
    with np.load(src,allow_pickle=False) as z:
        keys=[m.identity(dict(liga=lg,fecha=str(day),jornada=int(w),local=h,visita=a))
              for lg,day,w,(h,a) in zip(z['liga'],z['fecha'],z['jornada'],z['equipos'],strict=True)]
        out=dict(zip(keys,zip(z['V2_panel_goles'],z['V2_uefa_goles'],z['H_panel_goles'],strict=True)))
        if len(out)!=len(keys):raise ValueError('Identidad ambigua en el paso 13')
        return out

def scenario():
    # Reutilizar únicamente la función de distribución, sin ejecutar ajustes ni escrituras del paso 12.
    src=r.MOD/'v2/paso12/ajuste_conjunto.py'
    constants={s.targets[0].id:ast.literal_eval(s.value)
        for s in ast.parse((r.MOD/'entrenar.py').read_text(encoding='utf8')).body
        if isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Name)
        and s.targets[0].id in ('PACE','DOM_SD')}
    scope=dict(np=np,math=math,nv=SimpleNamespace(ev=SimpleNamespace(a=SimpleNamespace(**constants))))
    module=ast.parse(src.read_text(encoding='utf8'))
    block=[s for s in module.body if (isinstance(s,ast.FunctionDef) and s.name=='distribution') or
           (isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Name) and s.targets[0].id in ('SIZE','T','SIGN','FACTOR')) or
           (isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Tuple) and ast.unparse(s.targets[0])=='(L, R)')]
    exec(compile(ast.Module(body=block,type_ignores=[]),str(src),'exec'),scope)
    return scope

def extend(league,prior,goals_only):
    combined={}
    for lg,rows in league.items():
        combined[lg]=list(rows)
        for t,w,teams,y,code,when in prior[lg]:
            if w or code or not '2025-07-01'<=when<'2026-07-01' or t!=m.day(when):
                raise ValueError('Fuera de la ventana histórica')
            extra=y.copy()
            if goals_only:extra[:,1:]=np.nan
            combined[lg].append((t,w,teams,extra,code,when))
        combined[lg].sort(key=lambda x:x[0])
    return combined

def factors(league,prior,keys):
    if not all('2026-07-01'<=k[0]<='2026-12-22' and k[2]>=2 for k in keys):
        raise ValueError('Solo se compara la muestra de 2026/27')
    cfg=m.frozen()
    if cfg!={'V2':(2,365,0),'H':(2,730,0)}:raise ValueError('Configuración distinta')
    a=m.forecast(league,keys,2026,cfg.values())
    b=m.forecast(extend(league,prior,True),keys,2026,cfg.values())
    c=m.forecast(extend(league,prior,False),keys,2026,cfg.values())
    result={}
    for k in keys:
        for lib in (a,b,c):
            for choice in cfg.values():
                if lib[choice][k]['hasta']>=k[0]:raise ValueError('Fuga temporal')
        def pair(run,name):
            return run[cfg[name]][k][name][2]
        h=pair(c,'H')[:,0]/pair(a,'H')[:,0]
        def raw(run):
            return (pair(run,'V2')[:,0]/np.maximum(pair(run,'H')[:,0],.05)**.25)**(1/.75)
        v=(raw(c)/raw(b))**.75*h**.25
        result[k]={name:(h if name=='H' else v,pair(c,name)-pair(a,name)) for name in cfg}
    return result

def adjust(base,ratio,delta):
    x=base.copy()
    x[:,0]*=ratio
    for col in [1,2,3,4,5,6,10]:
        if np.isfinite(delta[:,col]).all():x[:,col]=np.maximum(0,x[:,col]+delta[:,col])
    x[:,2]=np.maximum(x[:,2],x[:,0])
    x[:,1]=np.maximum(x[:,1],x[:,2])
    x[:,8]=np.minimum(x[:,8],x[:,1]-x[:,2])
    x[:,9]=np.minimum(x[:,9],x[::-1,2])
    if np.isfinite(x[:,10]).all():x[:,10]*=100/x[:,10].sum()
    return x

def predict():
    league,targets=m.read(2026)
    active=current()
    params=rates()
    if targets.keys()!=active.keys() or params.keys()!=active.keys():raise ValueError('Muestras no emparejadas')
    data=json.loads(r.V2.read_bytes())
    keys=sorted(active)
    revised=factors(league,history(),keys)
    fn=scenario()
    matrix=fn['distribution']
    size=fn['SIZE']
    out=defaultdict(dict)
    for tag in ('V2','H'):
        ratio=np.stack([revised[k][tag][0] for k in keys])
        mu=np.stack([params[k][0 if tag=='V2' else 2] for k in keys])
        grid=matrix(mu*ratio,tag=='H')
        ix=np.argsort(-grid,axis=1,kind='stable')[:,:3]
        top=np.stack([ix//size,ix%size],axis=2)
        if tag=='V2':
            rates_uefa=np.stack([params[k][1] for k in keys])
            p=(matrix(rates_uefa*ratio,False)@fn['SIGN'])**1.25
            p/=p.sum(axis=1,keepdims=True)
        else:p=grid@fn['SIGN']
        for i,k in enumerate(keys):
            g=active[k]
            v=data['juegos'][g['key']]
            old=ref.baseline(k,tag,g,v,data['extras'].get(g['key']))
            estimate=adjust(old[2],*revised[k][tag])
            out[k][tag]=(old,(p[i],top[i],estimate))
    return out,targets

def evaluate():
    predictions,y=predict()
    scores={k:{t:[ref.metrics(p,y[k]) for p in ps] for t,ps in preds.items()}
            for k,preds in predictions.items()}
    rows=ref.compare(scores)
    with (HERE/'comparacion.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['liga','familia','metrica','n','referencia','x62','delta','ic025','ic975','iguales'])
        w.writerows(rows)
    for row in rows:
        if row[0]=='Total' and row[2] in ['1X2','principal','top3','logloss','RPS']:
            print(row[1],row[2],*[round(v,6) for v in row[4:9]])

if __name__=='__main__':evaluate()
