"""X6.1. Se reutiliza el ajuste nacional del paso 13 en un espacio de nombres aislado."""
import ast
from pathlib import Path
from collections import defaultdict
from datetime import date
from types import SimpleNamespace
from itertools import product
import json, math
import numpy as np
from .cobertura import r, HERE, FIELDS, data
from ..x1.fuentes import norm
from ..x5.registrar import proof,write_once

def day(d):return date.fromisoformat(d).toordinal()
CODE={v:k for k,v in r.FOLDERS.items()}
GRID=list(product((1,2,3),(180,365,730),(0,1)))
SOURCE=r.MOD/'v2/paso13/uefa.py'
FIX=HERE/'congelado.json'
def core():
    fs=[n for n in ast.parse(SOURCE.read_text(encoding='utf8')).body
        if isinstance(n,ast.FunctionDef) and n.name in ('v2_fit','v2_predict')]
    assert len(fs)==2
    scope=dict(np=np,day=day,RIDGE=12,PESO_REMATES=.50)
    exec(compile(ast.Module(body=fs,type_ignores=[]),str(SOURCE),'exec'),scope)
    return scope

def identity(g):
    lg=CODE[g['liga']]
    return (g['fecha'],lg,g['jornada'],lg+'/'+norm(g['local']),lg+'/'+norm(g['visita']))

def read(year):
    if year not in (2024,2026):raise ValueError('Año excluido')
    rows=data([2023,2024] if year==2024 else [2023,2024,2026])
    history=defaultdict(list)
    targets={}
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        assert a['id']==b['id'] and a['club']==b['rival']
        lg=a['competicion']
        pair=(a['club'],b['club'])
        y=np.array([[x[k] for k in FIELDS] for x in [a,b]],float)
        domestic=a['tipo']=='liga'
        w=a['jornada'] or 0
        wk=w if a['temporada']==year else 0
        key=(a['fecha'],lg,w,*pair)
        if a['temporada']==year and domestic and (year==2024 or w>=2):
            assert key not in targets
            targets[key]=y
        for code in ({lg} if domestic else {t.split('/')[0] for t in pair}-{'ext'}):
            history[code].append((day(a['fecha']),wk if domestic else 0,pair,y,lg if not domestic else '',a['fecha']))
    return history,targets

def dist(rates):
    rates=np.clip(rates,.02,8.)
    z=np.arange(26)
    pm=np.exp(np.log(rates[:,None])*z-rates[:,None]-np.array([math.lgamma(i+1) for i in z]))
    mat=np.outer(*pm);mat/=mat.sum()
    probs=np.array([np.tril(mat,-1).sum(),mat.trace(),np.triu(mat,1).sum()])
    top=np.argsort(-mat.ravel(),kind='stable')[:3]
    return probs,np.column_stack(np.unravel_index(top,mat.shape))

def pred(x,sign=None):
    p,top=dist(x[:,0])
    if sign is not None:
        p=dist(sign)[0]**1.25
        p/=p.sum()
    return p,top,x

def weighted(y,w):
    w=w[:,None,None]
    den=(w*np.isfinite(y)).sum(0)
    return np.divide(np.nansum(y*w,0),den,out=np.full_like(den,np.nan),where=den>0)

def forecast(history,keys,year,configs):
    lib=core()
    groups=defaultdict(list)
    out={k:{} for k in configs}
    for key in keys:groups[key[:3]].append(key)
    for (d,lg,w),batch in sorted(groups.items()):
        cut=day(d)
        earlier=[a for a in history[lg] if a[0]<cut and (not w or a[1]<w)]
        if not earlier:raise ValueError((lg,d,'Sin historia'))
        engine=SimpleNamespace(inicio=date(year,7,1).toordinal(),remates={},partidos={lg:[]})
        for t,j,clubs,y,code,_ in earlier:
            if not code:
                engine.partidos[lg].append((t,*clubs,*y[:,0],j))
                if np.isfinite(y[:,1:3]).all():engine.remates[lg,t,*clubs]=y[:,1:3]
        lib['PRIOR_NUEVO']=.1 if year==2024 else 0.
        cache={}
        for years,half,extra in configs:
            limit=cut-years*365
            valid=[a for a in earlier if a[0]>=limit and (extra or not a[4])]
            assert valid and max(a[0] for a in valid)<cut
            block=(valid[0][0],half,extra)
            if block in cache:
                out[years,half,extra].update(cache[block])
                continue
            lib.update(VENTANA=years*365,MEDIA_VIDA=half)
            y=np.stack([a[3] for a in valid])
            weight=np.exp2(np.array([a[0]-cut for a in valid])/half)
            domestic=np.array([not a[4] for a in valid])
            mu=weighted(y[domestic],weight[domestic])
            if not np.isfinite(mu[:,0]).all(): raise ValueError('Faltan goles')
            teams=defaultdict(list)
            events=[]
            for i,(t,j,clubs,values,code,when) in enumerate(valid):
                for side,team in enumerate(clubs):teams[team].append((i,side))
                if code and np.isfinite(values[:,0]).all():
                    events.append(dict(cup=code,d=when,keys=clubs,stats=values[:,:3],wk=0))
            lib['CUPS']={e['cup']:e['cup'] for e in events}
            fit=lib['v2_fit'](engine,lg,cut,w or 999,[])
            ext=lib['v2_fit'](engine,lg,cut,w or 999,events) if events else fit
            assert max(fit['ultima'],ext['ultima'])<cut
            result={}
            for key in batch:
                clubs=key[3:]
                rates=[]
                for side,t in enumerate(clubs):
                    ix,home=np.array(teams[t],int).reshape(-1,2).T
                    anchor=mu[[side,1-side]]
                    pair=np.stack([y[ix,home],y[ix,1-home]],1)
                    wt=(weight[ix]*np.where(home==side,1.,.65))[:,None,None]
                    num=np.nansum(pair*wt,0)
                    den=(np.isfinite(pair)*wt).sum(0)
                    rates.append(np.stack([(num+k*anchor)/(den+k) for k in [5,10]]))
                h,v=np.stack([.5*(rates[j][:,0]+rates[1-j][:,1]) for j in range(2)],1)
                for z in (h,v):
                    if np.isfinite(z[:,10]).all():z[:,10]*=100/z[:,10].sum()
                v[:,0]=lib['v2_predict'](fit,clubs)**.75*h[:,0]**.25
                sign=lib['v2_predict'](ext,clubs)**.75*h[:,0]**.25
                result[key]={'V2':pred(v,sign),'H':pred(h),'hasta':valid[-1][-1]}
            cache[block]=result
            out[years,half,extra].update(result)
    return out

def select():
    history,targets=read(2024)
    g=forecast(history,targets,2024,GRID)
    rows=[]
    for cfg,matches in g.items():
        for tag in ('V2','H'):
            scores=[]
            for key,y in targets.items():
                p,top,_=matches[key][tag]
                k=int(1-np.sign(y[0,0]-y[1,0]))
                scores.append([-math.log(p[k]),np.argmax(p)==k,(top[0]==y[:,0]).all(),(top==y[:,0]).all(1).any()])
            loss,sign,one,three=np.mean(scores,0)
            rows.append(dict(modelo=tag,config=cfg,n=len(scores),loss=loss,signo=sign,principal=one,top3=three))
    winners={t:min((a for a in rows if a['modelo']==t),key=lambda x:(x['loss'],x['config'])) for t in ('V2','H')}
    import csv
    if FIX.exists():raise ValueError('Configuración ya congelada')
    with (HERE/'seleccion.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
    write_once(FIX,dict(version='X6.1',utc=r.iso(r.now()),seleccion=winners,
                        motor=proof(Path(__file__).read_text(encoding='utf8')),ajuste=proof(SOURCE.read_text(encoding='utf8'))))
    print(winners)

def frozen():
    fix=json.loads(FIX.read_bytes())
    assert fix['motor']==proof(Path(__file__).read_text(encoding='utf8')) and fix['ajuste']==proof(SOURCE.read_text(encoding='utf8'))
    return {k:tuple(v['config']) for k,v in fix['seleccion'].items()}

if __name__=='__main__':select()
