"""Ajuste cronológico de intensidad. Los datos del día se incorporan tras emitir."""
from dataclasses import dataclass
from itertools import groupby
import numpy as np
from ..r2.datos import require
from ..r2.entrenar import by_order

LENGTHS=np.array([15,15,15,1,15,15,15,1],float)
STAGES=np.repeat(np.arange(8),LENGTHS.astype(int))
NAMES=("1–15","16–30","31–45","45+","46–60","61–75","76–90","90+")
DESIGN=np.zeros((8,3,3,12))
for _b,_s,_d in np.ndindex(8,3,3):
    x=DESIGN[_b,_s,_d]
    x[_b]=1
    if _s!=1:x[8+_s//2]=1
    if _d!=1:x[10+_d//2]=1
DESIGN=DESIGN.reshape(-1,12)
RIDGE=12.
BANDS=len(LENGTHS)


def slot(minute,added):
    require(1<=minute<=90 and added>=0 and (not added or minute in (45,90)),"Tiempo imposible")
    if added:return 45 if minute==45 else 91
    return minute-1+int(minute>45)


def state(gap):
    return 0 if gap<0 else (1 if gap==0 else 2)


def features(mu,events):
    """Exposición y acciones de UN partido previo. No se estiman segundos ausentes."""
    history=np.zeros((3,8,3,3),float)
    goals=[0,0];cards=[0,0];i=0
    for t,band in enumerate(STAGES):
        for team in (0,1):
            score=state(goals[team]-goals[1-team])
            advantage=state(cards[1-team]-cards[team])
            history[0,band,score,advantage]+=mu[team]/92
        while i<len(events) and slot(*events[i][:2])==t:
            _,_,_,red,team=events[i]
            score=state(goals[team]-goals[1-team])
            advantage=state(cards[1-team]-cards[team])
            history[1+red,band,score,advantage]+=1
            (cards if red else goals)[team]+=1
            i+=1
    require(i==len(events) and abs(history[0].sum()-sum(mu))<1e-10,"Cronología fuera de orden")
    return history


@dataclass(frozen=True)
class Rates:
    beta:np.ndarray
    goal:np.ndarray
    red:np.ndarray


def fit(stats):
    exposure,goals,red=stats
    beta=np.zeros(12)
    for _ in range(40):
        mean=exposure.ravel()*np.exp(DESIGN@beta)
        gradient=DESIGN.T@(mean-goals.ravel())+RIDGE*beta
        hess=(DESIGN.T*mean)@DESIGN+RIDGE*np.eye(12)
        step=np.linalg.solve(hess,gradient)
        beta-=step
        if max(abs(step))<1e-10:break
    else:raise ArithmeticError("Ajuste temporal sin convergencia")
    rates=(np.exp(DESIGN@beta).reshape(8,3,3)*LENGTHS[:,None,None]/92)
    share=(red.sum(axis=(1,2))+12*LENGTHS/92)/(red.sum()+12)
    require(abs(share.sum()-1)<1e-12 and np.isfinite(rates).all(),"Intensidades inválidas")
    return Rates(beta,rates,share)


def walk(refs,events):
    """Acumula fechas completas. Las jornadas adelantadas se excluyen en la propia liga."""
    history=[]
    totals=np.zeros((3,8,3,3))
    groups=[];parameters=[]
    for day,batch in groupby(sorted(refs,key=by_order),key=lambda g:g.day):
        games=list(batch)
        for (league,week),items in groupby(games,key=lambda g:(g.league,g.week)):
            targets=list(items)
            exclude=[z for g,z in history if g.league==league and g.week>=week]
            prior=[g for g,z in history if g.league!=league or g.week<week]
            stats=totals.copy()
            if exclude:stats-=np.sum(exclude,axis=0)
            stats[np.abs(stats)<1e-11]=0.
            require(np.min(stats)>=0 and all(g.day<day for g in prior),"Corte incorrecto")
            params=fit(stats)
            lag=max((g.day for g in prior),default="")
            w=max((g.week for g in prior if g.league==league),default=0)
            require(w<week and lag<day and all(refs[g].through<day for g in targets),"Datos posteriores")
            params_id=len(parameters)
            audit=dict(indice=params_id,liga=league,jornada=week,fecha=day,partidos=len(targets),
                       anteriores=len(prior),hasta=lag,jornada_liga=w,goles=int(stats[1].sum()),
                       rojas_campo=int(stats[2].sum()))
            for i,v in enumerate(params.beta):
                audit[("min_"+NAMES[i] if i<8 else ("perdiendo","ganando","inferioridad","superioridad")[i-8])]=float(np.exp(v))
            for band,p in zip(NAMES,params.red):audit["peso_roja_"+band]=float(p)
            parameters.append(audit)
            groups.extend((g,params,params_id) for g in targets)
        for g in games:
            row=features(refs[g].mu,events[g])
            history.append((g,row))
            totals+=row
    return groups,parameters
