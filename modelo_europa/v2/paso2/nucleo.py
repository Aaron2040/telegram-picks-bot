"""Poisson L2 por perspectiva de equipo. Sin fichajes, cuotas ni datos del partido a predecir."""
from collections import defaultdict
from datetime import date
from itertools import product
import math
import numpy as np
from datos import START,FINAL,FREEZE

NAMES=['localia','ataque','defensa_rival','forma_ataque_10','forma_concedida_10_rival',
       'descanso_liga','descanso_liga_rival','continuidad_previa','continuidad_previa_rival']
HALVES=(75,150,300)
CONFIG=list(product(HALVES,(15,75,300),(5,7,9)))
FOLDS=('2025-07-01','2025-10-01','2026-01-01','2026-04-01',
       '2026-07-01','2026-08-01','2026-09-01','2026-10-01','2026-11-01',FINAL)
assert len(NAMES)<25


def features(matches,half):
    """Las entradas del historial tienen día, temporada, jornada, GF, GC, rivales esperados, XI."""
    memory=defaultdict(list)
    tournaments=defaultdict(list)
    x=np.empty((len(matches),2,len(NAMES)))
    prior=np.empty(len(matches))
    last=[]
    for j,m in enumerate(matches):
        d=date.fromisoformat(m.day).toordinal()
        year,week=m.season,m.week
        def legal(r):
            return r[0]<d and (year!=r[1] or not week or r[2]<week)
        lg=[r for r in tournaments[m.league] if r[0]>=d-365 and legal(r)]
        rate=(sum(r[3] for r in lg)+55.)/(2*len(lg)+40)
        prior[j]=rate
        def profile(club):
            obs=[r for r in memory[m.league,club] if legal(r)]
            if not obs:return (0.,0.,0.,0.,np.nan,np.nan,None)
            # Contracción a la media de liga con seis partidos equivalentes.
            weights=[2**((r[0]-d)/half) for r in obs]
            def strength(i):
                goals=sum(w*r[i] for w,r in zip(weights,obs))
                return math.log((goals+6*rate)/((sum(weights)+6)*rate))
            def form(i):
                # Residuo ante la capacidad que tenía el rival ANTES de ese día.
                pairs=[(2**(-k/5),r[i],r[i+2]) for k,r in enumerate(reversed(obs[-10:]))]
                return math.log((sum(w*v for w,v,b in pairs)+4*rate)/(sum(w*b for w,v,b in pairs)+4*rate))
            gap=d-obs[-1][0]
            rest=min(14,gap) if gap<=45 else np.nan
            cont=np.nan
            if len(obs)>=2 and obs[-2][1]==year and obs[-2][7] and obs[-1][7]:
                cont=len(obs[-2][7]&obs[-1][7])/11
            return (strength(3),strength(4),form(3),form(4),rest,cont,obs[-1][0])
        profiles=[profile(c) for c in m.clubs]
        last.append([p[-1] for p in profiles])
        for i,club in enumerate(m.clubs):
            ours,opp=profiles[i],profiles[1-i]
            x[j,i]=[1-i,ours[0],opp[1],ours[2],opp[3],ours[4],opp[4],ours[5],opp[5]]
            if m.score is not None:
                venue=1.10 if i==0 else .90
                memory[m.league,club].append((d,year,week,m.score[i],m.score[1-i],
                    rate*math.exp(opp[1])*venue,rate*math.exp(opp[0])*(2-venue),m.starters[i]))
        if m.score is not None:
            tournaments[m.league].append((d,year,week,sum(m.score)))
    assert all(v is None or v<date.fromisoformat(m.day).toordinal() for m,pair in zip(matches,last) for v in pair)
    return x,prior


def design(z,center,std):
    # Ausencia de un dato = sin contribución centrada. No se fabrica una baja ni un día de descanso.
    centered=np.divide(z-center,std)
    return np.concatenate([np.ones((*z.shape[:-1],1)),np.where(np.isfinite(centered),centered,0.)],axis=-1)


def fit(x,prior,y,train,cfg):
    half,penalty,k=cfg
    z=x[train,:,:k].reshape(-1,k)
    target=y[train].reshape(-1)
    offset=np.log(prior[train]).repeat(2)
    valid=np.isfinite(z)
    n=valid.sum(0)
    center=np.nansum(z,axis=0)/np.maximum(n,1)
    sd=np.sqrt(np.nansum((z-center)**2,axis=0)/np.maximum(n,1))
    sd=np.where(sd>1e-8,sd,1.)
    mat=design(z,center,sd)
    beta=np.zeros(k+1)
    reg=np.diag([0]+[penalty]*k)
    for _ in range(40):
        mu=np.exp(offset+mat@beta)
        grad=mat.T@(mu-target)+reg@beta
        step=np.linalg.solve((mat.T*mu)@mat+reg,grad)
        beta-=step
        if abs(step).max()<1e-8:break
    else:raise ArithmeticError('Poisson sin convergencia')
    return dict(config=list(cfg),variables=NAMES[:k],center=center.tolist(),sd=sd.tolist(),coef=beta.tolist(),
                entrenados=int(train.sum()),observaciones=n.tolist())


def predict(model,x,prior,idx):
    k=len(model['variables'])
    return prior[idx,None]*np.exp(design(x[idx,:,:k],model['center'],model['sd'])@model['coef'])


def units(matches):
    days=np.array([m.day for m in matches])
    final=np.array([m.score is not None for m in matches])
    test=np.array([bool(m.panel) and m.week>=2 for m in matches])
    y=np.array([m.score if m.score is not None else (np.nan,np.nan) for m in matches],dtype=float)
    return days,final,test,y


def nll(mu,y):
    return (mu-y*np.log(mu)+np.array([[math.lgamma(v+1) for v in pair] for pair in y])).sum(1)


def develop(matches,features_by_half):
    # Selección prospectiva, solo con cortes TERMINADOS antes de cada nuevo mes.
    days,finished,test,y=units(matches)
    losses=np.zeros(len(CONFIG))
    preds={}
    log=[]
    n=0
    for cut,stop in zip(FOLDS,FOLDS[1:]):
        train=finished&(days<cut)
        valid=finished&(days>=cut)&(days<stop)
        assert max(days[train])<cut and max(days[valid])<stop<=FINAL
        winner=int(losses.argmin()) if n else None
        error=[]
        for j,cfg in enumerate(CONFIG):
            x,prior=features_by_half[cfg[0]]
            model=fit(x,prior,y,train,cfg)
            mu=predict(model,x,prior,valid)
            if winner==j:
                for i,val in zip(np.where(valid)[0],mu):
                    if test[i]:preds[int(i)]=(val,cut,cfg)
            error.append(float(nll(mu,y[valid]).sum()))
        log.append(dict(desde=cut,hasta_exclusivo=stop,n=int(valid.sum()),previos=int(train.sum()),
                        configuracion_previa=CONFIG[winner] if winner is not None else None,
                        perdidas_por_configuracion=error))
        n+=int(valid.sum())
        losses+=error
    chosen=CONFIG[int(losses.argmin())]
    x,prior=features_by_half[chosen[0]]
    train=(days<FINAL)&finished
    model=fit(x,prior,y,train,chosen)
    model.update(corte_exclusivo=FINAL,ultimo_entrenado=str(max(days[train])),fin_datos=FREEZE,
                 validacion=n,log_loss_validacion=float(losses.min()/n))
    for i,val in zip(np.where(test&(days>=FINAL))[0],predict(model,x,prior,test&(days>=FINAL))):
        preds[int(i)]=(val,FINAL,chosen)
    assert len(preds)==int(test.sum())
    return model,preds,dict(configuraciones=CONFIG,validacion=log,perdida_media=(losses/n).tolist())


def poisson(mu):
    """Probabilidades por suma directa de la distribución, sin ruido Monte Carlo."""
    size=max(32,int(8*np.max(mu)+15))
    grid=np.arange(size)
    logs=np.array([math.lgamma(i+1) for i in grid])
    masses=np.exp(grid*np.log(mu[:,None])-mu[:,None]-logs)
    joint=np.outer(*masses)
    assert abs(joint.sum()-1)<1e-10
    return joint


def outcome(p):
    return np.array([np.tril(p,-1).sum(),np.trace(p),np.triu(p,1).sum()])/p.sum()


def top(p,k=5):
    return [dict(local=int(i//len(p)),visita=int(i%len(p)),probabilidad=float(p.flat[i]))
            for i in np.argsort(-p.ravel(),kind='stable')[:k]]


def output(mu):
    p=poisson(mu)
    return dict(estimacion=[[float(mu[0])],[float(mu[1])]],probabilidad=outcome(p).tolist(),marcadores=top(p))
