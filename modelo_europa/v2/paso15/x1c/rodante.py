"""X1c.1, reajuste progresivo sin torneos externos."""
from pathlib import Path
import csv, json, os, math, hashlib
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from collections import defaultdict
from itertools import groupby,product
import numpy as np
from ..x1.desarrollo import datos as d, cobertura as cov, modelo as glm
from ..x1.desarrollo.entrenar import replay

ROOT=Path(__file__).resolve().parent
FROZEN=ROOT.parent/'x1/entrega/desarrollo'
CACHE=ROOT.parent/'privado/x1c.1'
GRID=list(product((180,365,730),(1,3,12,48,96,192)))
TARGETS=['goles',*d.METRICS,'posesion']
NAMES=['nucleo','X1a']

def prepare():
    games=d.domestic()
    d.chances(games)
    memory=defaultdict(list)
    for day,group in groupby(games,key=lambda g:g['day']):
        batch=list(group)
        for g in batch:
            if g['y'] not in (2023,2024):raise ValueError('Temporada no admitida')
            pair=[cov.club(cov.earlier(memory[g['lg'],t],day),i) for i,t in enumerate(g['teams'])]
            g['features']={k:[a[k] for a in pair] for k in cov.BASE if all(k in a for a in pair)}
        for g in batch:
            for i,t in enumerate(g['teams']):memory[g['lg'],t].append((g,i))
    return games

def frozen(name):
    return json.loads((FROZEN/(name+'.json')).read_bytes())

def inputs(games,k,name):
    ref=frozen(name)
    spec=ref['componentes'][ref['seleccion'][k]]
    base=frozen('nucleo')
    leagues=base['componentes'][base['seleccion'][k]]['ligas']
    allowed=[g for g in games if g['lg'] in leagues and k in g['actual']]
    test=[g for g in allowed if g['y']==2024]
    keep=lambda g:g['lg'] in spec['ligas'] and all(b in g['features'] for b in spec['bloques'])
    pool=[g for g in allowed if g['y']==2023 and keep(g)]
    assert len(pool)==spec['n'] and 'carga' not in spec['bloques']
    mask=np.array([keep(g) for g in test])
    return pool,test,mask,spec

def matrix(pool,test,mask,spec,k):
    # La escala se fija solo en los juegos del entrenamiento inicial. Cada nueva
    # categoría entra como coeficiente neutral, penalizado hasta su primera fecha.
    rows=pool+[g for g,ok in zip(test,mask) if ok]
    meta=dict(spec)
    meta['clubes']=sorted({glm.club_id(g['lg'],t) for g in rows for t in g['teams']})
    _,(cats,z,m)=glm.design(rows,meta['bloques'],meta)
    y=np.array([g['actual'][k] for g in rows],float).ravel()
    prop=k=='posesion'
    if prop:y/=100.
    days=np.repeat([g['day'].toordinal() for g in rows],2)
    assert np.all(np.diff(days)>=0)
    pairs=np.array([cats[:,i]*m+cats[:,j] for i,j in [(0,1),(0,2),(1,2)]])
    return cats,z,m,y,days,prop,pairs

def fit(mat,n,cut,half,lam,b):
    cats,z,m,y,days,prop,pairs=mat
    assert days[n-1]<cut and (n==len(days) or days[n]>=cut)
    w=np.exp2((days[:n]-cut)/half)
    cats=cats[:n].T
    z=z[:n]
    y=y[:n]
    if b is None:
        b=np.zeros(m+z.shape[1])
        mu=np.average(y,weights=w)
        b[m]=math.log(mu/(1-mu)) if prop else math.log(mu)
    reg=np.full(len(b),float(lam))
    reg[m]=0.
    def linear(beta):
        return beta[cats[0]]+beta[cats[1]]+beta[cats[2]]+z@beta[m:]
    for step in range(35):
        eta=linear(b)
        mu=1/(1+np.exp(-eta)) if prop else np.exp(eta)
        err=(mu-y)*w
        grad=reg*b
        grad[m:]+=z.T@err
        for ix in cats:grad[:m]+=np.bincount(ix,err,minlength=m)
        if abs(grad).max()<1.e-6:return b
        var=mu*w
        if prop:var*=1-mu
        h=np.diag(reg)
        wz=z*var[:,None]
        h[m:,m:]+=z.T@wz
        diag=np.diag_indices(m)
        for ix in cats:
            h[diag]+=np.bincount(ix,var,minlength=m)
            for j,col in enumerate(wz.T):
                h[:m,m+j]+=np.bincount(ix,col,minlength=m)
        h[m:,:m]=h[:m,m:].T
        for combo in pairs:
            flat=np.bincount(combo[:n],var,minlength=m*m).reshape(m,m)
            h[:m,:m]+=flat+flat.T
        delta=np.linalg.solve(h,grad)
        b=b-delta/max(1.,abs(linear(delta)).max()/1.5)
    raise ArithmeticError('Sin convergencia')

def roll(mat,n0,half,lam,end=None):
    cats,z,m,y,days,prop,_=mat
    dates=np.unique(days[n0:])[:end]
    out=[]
    b=None
    for dt in dates:
        lo,hi=np.searchsorted(days,[dt,dt+1])
        b=fit(mat,lo,dt,half,lam,b)
        eta=glm.linear((cats[lo:hi],z[lo:hi],m),b).reshape(-1,2)
        p=1/(1+np.exp(-eta)) if prop else np.exp(eta)
        if prop:p=100*p/p.sum(1,keepdims=True)
        out.append(p)
    return np.vstack(out)

def run(args):
    k,half=args
    games=prepare()
    output={}
    for name in NAMES:
        pool,test,mask,spec=inputs(games,k,name)
        mat=matrix(pool,test,mask,spec,k)
        for a,lam in GRID:
            if a!=half:continue
            p=roll(mat,2*len(pool),half,lam)
            full=output['nucleo'+str(lam)].copy() if name=='X1a' else np.empty((len(test),2))
            full[mask]=p
            assert np.isfinite(full).all()
            output[name+str(lam)]=full
    dst=CACHE/f'{k}-{half}.npz'
    np.savez_compressed(dst,**output)
    return dst.name

if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for path in pool.map(run,product(TARGETS,(180,365,730))):
            print(path,flush=True)
