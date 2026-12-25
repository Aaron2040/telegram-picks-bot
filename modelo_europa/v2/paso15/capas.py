"""Capas posteriores al entrenamiento. No ajustan parámetros del modelo base."""
import math
from collections import defaultdict
import numpy as np
from . import registro as r
from .cuotas import score

def calibrated(p):
    a=np.asarray(p,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all() or np.any(a<0) or not np.isclose(a.sum(),1):
        raise ValueError('Terna 1X2 inválida')
    q=a**1.25
    return (q/q.sum()).tolist()

def signs(row,options):
    original=row['probabilidad']
    return calibrated(original) if options['calibrar'] else list(original)

def save_cal():
    if r.flags()['registro'] and r.flags()['calibrar']:
        return r.extend('V2_cal',lambda b:dict(version='V2-T080',original=b['V2']['probabilidad'],
                                           probabilidad=calibrated(b['V2']['probabilidad'])))
    return 0

def level(p):
    x=max(p)
    return 'Alta' if x>=.6 else 'Media' if x>=.5 else 'Baja'

def confidence(history,targets):
    # Incorpora los resultados una vez emitidas todas las previas de la fecha.
    totals=defaultdict(lambda:[0,0])
    days=defaultdict(list)
    for row,y in history:
        if y is not None:days[row['fecha']].append((row,y))
    obs=defaultdict(list)
    for t in targets:obs[t['fecha']].append(t)
    out={}
    for day in sorted(days.keys()|obs.keys()):
        for row in obs[day]:
            lev=level(row['probabilidad'])
            n,ok=totals[lev]
            out[r.ident(row)]=dict(nivel=lev,n=n,aciertos=ok)
        for row,y in days[day]:
            p=row['probabilidad'];counts=totals[level(p)]
            counts[0]+=1
            counts[1]+=int(int(np.argmax(p))==(0 if y[0]>y[1] else 1 if y[0]==y[1] else 2))
    return out

def factors(history,targets):
    # Acumulados del modelo publicado sin retroalimentar los factores.
    sums=defaultdict(lambda:[150.,150.])
    previous=defaultdict(list)
    for row,y in history:
        if y is not None:previous[row['fecha']].append((row,y))
    groups=defaultdict(list)
    for row in targets:groups[row['fecha']].append(row)
    result={}
    for date in sorted(previous.keys()|groups.keys()):
        for row in groups[date]:
            obs,exp=sums[row['liga']]
            result[r.ident(row)]=min(1.12,max(.95,obs/exp))
        for row,goals in previous[date]:
            s=sums[row['liga']]
            s[0]+=sum(goals)
            s[1]+=sum(t[0] for t in row['estimacion'])
    return result

def goal_rates(row,factor):
    return np.array([t[0] for t in row['estimacion']])*factor

AX=np.arange(24)
LOGFAC=np.array([math.lgamma(i+1) for i in AX])
def poisson(mu):
    q=np.exp(np.log(np.asarray(mu)[:,None])*AX-LOGFAC-np.asarray(mu)[:,None])
    mat=q[0,:,None]*q[1,None,:]
    return mat/mat.sum()

def leading(mat,size=5):
    return [(int(j//24),int(j%24)) for j in np.argsort(-mat.ravel(),kind='stable')[:size]]

def save_goals(history,targets):
    if not r.flags()['registro']:return 0
    fs=factors(history,targets)
    def proposal(record):
        factor=fs.get(tuple(record['partido']))
        if factor is None:return None
        mu=goal_rates(record['V2'],factor)
        matrix=poisson(mu)
        return dict(version='V2-factor-150-ensayo',factor=factor,goles=mu.tolist(),
                probabilidad=signs(record['V2'],r.flags()),
                marcadores=[dict(local=a,visita=b,probabilidad=matrix[a,b]) for a,b in leading(matrix)])
    return r.extend('V2_goles_ensayo',proposal)

MASK=np.sign(AX[None,:]-AX[:,None])+1
def align(mat,p):
    old=np.bincount(MASK.ravel(),mat.ravel(),minlength=3)
    if min(old)<=0 or not np.isclose(sum(p),1) or min(p)<0:raise ValueError('Matriz o signo inválido')
    return mat*(np.asarray(p)/old)[MASK]

def grid(row,options,factor=1.,purpose='simulacion'):
    mu=goal_rates(row,factor if options['goles'] else 1.)
    base=poisson(mu)
    if options[purpose]:return align(base,signs(row,options))
    return base

def draw(mat,seed,size):
    cdf=mat.ravel().cumsum()
    cdf[-1]=1.
    idx=np.searchsorted(cdf,np.random.default_rng(seed).random(size),side='right')
    return np.column_stack((idx//24,idx%24))

def save_grid():
    if not r.flags()['registro']:return 0
    opt=r.flags()
    def propose(row):
        base=row['V2'];p=signs(base,opt)
        mat=align(poisson(goal_rates(base,1)),p)
        return dict(version='V2-matriz-1X2',probabilidad=p,
                    marcadores=[dict(local=a,visita=b,probabilidad=mat[a,b]) for a,b in leading(mat)])
    return r.extend('V2_matriz',propose)
