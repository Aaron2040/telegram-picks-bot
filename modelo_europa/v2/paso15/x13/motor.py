"""Reproducciones de investigación. Sin dependencias de escritura de producción."""
from .datos import (np, BASE, PR, LG, F, sys, read, keys, date, ensure, roster, Counter, defaultdict)
import math
from itertools import groupby
from scipy.optimize import minimize
from scipy.special import gammaln
from ..x8 import motor as cb
sys.path.append(str(BASE/'privado/control-x73/lib'))
from ..x73 import especialistas as sp

WEIGHT=dict(L=1.,U=.50,C=.25,D=.25)

def select(data,year,spec):
    start=max(spec['start'],year-2 if spec['short'] else 0)
    league=[g for g in data if start<=g['y']<=year and g['kind']=='L']
    by=roster(league)
    rows=league.copy()
    for g in data:
        k,y=g['kind'],g['y']
        if y<start or y>year or 'goles' not in g['z']:continue
        teams={g['h'],g['a']}
        if k in ('U','C') and spec['cups'] and all(t[:3] in LG and t in by[y,t[:3]] for t in teams):
            rows.append(g)
        if k=='D' and y<year and spec['second']:
            lg=g['lg'][:3]
            if teams & (by[y+1,lg]-by[y,lg]):
                rows.append(g)
    return sorted(rows,key=keys)

def available(g):
    return str(g['y']+1)+'-07-01' if g['kind']=='D' else g['day']

def ordinal(day):
    return date.fromisoformat(day).toordinal()

def freq(rows,year):
    return dict(Counter(g['kind']+('_prev' if g['y']<year else '_curso') for g in rows))

def poisson(rows,year,half):
    rows=sorted(rows,key=lambda g:(available(g),keys(g)))
    clubs=sorted({g[t] for g in rows for t in ['h','a']})
    ids={t:i for i,t in enumerate(clubs)}
    ts=np.array([[ids[g['h']],ids[g['a']]] for g in rows])
    # Las columnas aún sin observaciones tienen coeficiente neutro por L2.
    off=len(LG)
    n=len(ids)
    a=off+ts.ravel()
    d=off+n+ts[:,::-1].ravel()
    leagues=np.repeat([LG.index(g['lg'][:3]) if g['kind']!='U' else 0 for g in rows],2)
    for i,g in enumerate(rows):
        if g['kind']=='U':
            leagues[2*i:2*i+2]=[LG.index(g[t][:3]) for t in ('h','a')]
    site=np.tile([1.,-1.],len(rows))
    y=np.array([g['z']['goles'] for g in rows],float).ravel()
    age=np.repeat([ordinal(g['day']) for g in rows],2)
    gate=np.repeat([ordinal(available(g)) for g in rows],2)
    w=np.repeat([WEIGHT[g['kind']] for g in rows],2)
    b=np.zeros(off+2*n+2)
    targets=defaultdict(list)
    for i,g in enumerate(rows):
        if g['y']==year and g['kind']=='L':targets[g['day']].append(i)
    out=[]
    for day,ii in sorted(targets.items()):
        t=ordinal(day)
        end=np.searchsorted(gate,t)
        ensure(end>0 and gate[end-1]<t<=gate[end] and age[:end].max()<t,'Fuga en Poisson')
        wt=w[:end]*np.exp2((age[:end]-t)/half)
        def obj(b):
            z=b[a[:end]]+b[d[:end]]+b[leagues[:end]]+b[-1]+b[-2]*site[:end]
            mu=np.exp(z)
            err=(mu-y[:end])*wt
            grad=3*b
            grad[-1]=err.sum()
            grad[-2]+=np.sum(err*site[:end])
            for ix in (a,d,leagues):
                grad+=np.bincount(ix[:end],err,minlength=len(b))
            loss=np.sum((mu-z*y[:end])*wt)+1.5*np.sum(b[:-1]**2)
            return loss,grad
        fit=minimize(obj,b,method='L-BFGS-B',jac=True,options={'maxiter':300,'ftol':1e-11,'gtol':1e-6})
        ensure(fit.success or np.max(np.abs(fit.jac))<.005,str(fit.message))
        b=fit.x
        j=(np.array(ii)[:,None]*2+[0,1]).ravel()
        out.extend(np.exp(b[a[j]]+b[d[j]]+b[leagues[j]]+b[-1]+b[-2]*site[j]).reshape(-1,2))
    return np.array(out)

def pi_rows(rows):
    ratings=defaultdict(lambda:[0.,0.])
    stats=defaultdict(list)
    counts=Counter()
    first=min(g['y'] for g in rows)
    ordered=sorted(rows,key=lambda g:(available(g),g['day'],keys(g)))
    for (avail,day),batch in groupby(ordered,key=lambda g:(available(g),g['day'])):
        dt=date.fromisoformat(day)
        updates=[]
        for g in batch:
            h,a=g['h'],g['a']
            delta=cb.pi(ratings[h][0])-cb.pi(ratings[a][1])
            warm=g['y']==first and min(counts[h],counts[a])<6
            updates.append((g,h,a,delta,warm))
            if g['kind']=='L' and not warm:
                basic=[*ratings[h],*ratings[a],delta,*[float(g['lg']==k) for k in cb.LEAGUES]]
                yield g,basic,cb.extras(stats[h],dt)+cb.extras(stats[a],dt)
        for g,h,a,delta,warm in updates:
            x,y=g['z']['goles']
            e=x-y-delta
            u=.06*math.copysign(3*math.log10(1+abs(e)),e)*WEIGHT[g['kind']]
            ratings[h][0]+=u
            ratings[h][1]+=.6*u
            ratings[a][1]-=u
            ratings[a][0]-=.6*u
            if g['kind']!='L':continue
            counts.update([h,a])
            if warm:continue
            shots=g['z'].get('arco',(None,None))
            for i,club in enumerate([h,a]):
                points=1 if x==y else 3*int((x>y)==(i==0))
                stats[club].append((dt,points,shots[i],shots[1-i]))

def cat(rows,year):
    train,test=[],[]
    for row in pi_rows(rows):
        (train if row[0]['y']<year else test).append(row)
    ensure(max(x[0]['day'] for x in train)<min(x[0]['day'] for x in test),'Fuga CatBoost')
    model=cb.CatBoostClassifier(loss_function='MultiClass',iterations=100,depth=5,
        learning_rate=.04,l2_leaf_reg=5,random_seed=2627,thread_count=1,task_type='CPU',
        bootstrap_type='No',random_strength=0,has_time=True,allow_writing_files=False,
        verbose=False,nan_mode='Min')
    y=[0 if h>a else 2 if h<a else 1 for h,a in (g['z']['goles'] for g,_,_ in train)]
    model.fit(cb.arrays(train,'X8-B'),y)
    ensure(list(model.classes_)==[0,1,2],'Signos')
    raw=model.predict(cb.arrays(test,'X8-B'),prediction_type='RawFormulaVal')
    return cb.calibrated(raw,1.15),len(y)

def arrays(games):
    y=np.full((len(games),2,len(sp.FIELDS)),np.nan)
    for i,g in enumerate(games):
        for j,k in enumerate(F):
            if k in g['z']:y[i,:,j]=g['z'][k]
    return y

def features(games):
    ids=list(map(keys,games))
    years=np.array([g['y'] for g in games])
    y=arrays(games)
    X,cuts=sp.features(ids,years,y)
    ensure(all(p<k[0] and (not k[2] or w<k[2]) for (p,w),k in zip(cuts,ids)),'Fuga LightGBM')
    return X,years,y

def stat(bundle,year,spec,j):
    X,ys,y=bundle
    start=max(spec['start'],year-2 if spec['short'] else 0)
    mask=(ys>=start)&(ys<year)&np.isfinite(y[:,:,j]).all(1)
    ensure(ys[mask].max()<year and not (spec['cups'] or spec['second']),'Corte X7.3')
    model=sp.train(X[mask,:,j],y[mask,:,j],j)
    mu=sp.predict(model,X[ys==year,:,j])
    if j==10:mu=100*mu/mu.sum(axis=1,keepdims=True)
    return mu,int(mask.sum())

def distribution(mu):
    axis=np.arange(26)
    pm=np.exp(axis*np.log(mu[:,:,None])-mu[:,:,None]-gammaln(axis+1))
    v=pm[:,0,:,None]*pm[:,1,None,:]
    p=np.stack((np.tril(v,-1).sum((1,2)),v.trace(axis1=1,axis2=2),np.triu(v,1).sum((1,2))),1)
    ensure(np.max(np.abs(p.sum(1)-1))<1e-7,'Masa insuficiente')
    order=np.argsort(-v.reshape(len(mu),-1),kind='stable')[:,:3]
    return p/p.sum(1,keepdims=True),np.stack(np.divmod(order,len(axis)),axis=2)
