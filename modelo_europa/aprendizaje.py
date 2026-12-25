"""Forma ajustada al calendario y selección de modelos sin observar el día pronosticado."""
import numpy as np
from entrenar import fit,apply
from datetime import date

def opponents(past,day):
    """Ataque y defensa regularizados. Reajustar la fuerza de los rivales vistos.
    No usa el calendario futuro, las clasificaciones finales ni el partido objetivo.
    """
    if not past:return {}
    teams=sorted({t for _,pair,_ in past for t in pair})
    ids={t:i for i,t in enumerate(teams)}
    num=len(ids)
    home,away=np.array([[ids[t] for t in pair] for _,pair,_ in past]).T
    yy=np.stack([y for _,_,y in past])
    w=np.exp2(-np.array([(date.fromisoformat(day)-date.fromisoformat(d)).days for d,_,_ in past])/65.)
    production=yy[:,:,0]*.28+yy[:,:,1]*.023+yy[:,:,2]*.15
    z=np.concatenate([production[:,:,None],yy],axis=-1)
    means=(np.sum(z*w[:,None,None],axis=0)+6*np.mean(z,axis=(0,1)))/(sum(w)+6)
    scaled=np.log((z+.65*np.maximum(means,.1)+.02)/(1.65*means+.02))
    residual=scaled-scaled.mean(axis=(0,1))
    own=np.r_[home,away];opp=np.r_[away,home]
    target=np.r_[residual[:,0],residual[:,1]]
    ws=np.tile(w,2)
    denom=(np.bincount(own,weights=ws,minlength=num)+4)[:,None]
    att=np.zeros((num,target.shape[1]));deff=np.zeros_like(att)
    for i in range(6):
        att.fill(0.)
        np.add.at(att,own,(target-deff[opp])*ws[:,None])
        att/=denom
        deff.fill(0.)
        np.add.at(deff,opp,(target-att[own])*ws[:,None])
        deff/=denom
    return {name:np.r_[att[idx],deff[idx]] for name,idx in ids.items()}

def adjusted(x,group):
    n=(x.shape[-1]-11)//2
    u,v=x[...,11:11+n],x[...,11+n:]
    assert n==128
    # 92 atributos de forma, 14 de contexto y 2 x 11 de calendario.
    attack=u[...,106:117]; defense=v[...,117:128]
    reverse=v[...,106:117]+u[...,117:128]
    force=attack+defense
    rates=np.stack([x[...,0],force[...,0],reverse[...,0],force[...,1],reverse[...,1],
                    u[...,91]-v[...,91],u[...,32]-v[...,32]],axis=-1)
    if group.startswith('rival'):return rates
    # La ausencia de informe es distinta de un parte que registra cero bajas.
    extra=np.stack([u[...,92]+v[...,93],v[...,92]+u[...,93],u[...,94]+v[...,94],
                    u[...,95]-v[...,95],u[...,96]-v[...,96],u[...,97]-v[...,97],
                    u[...,98]-v[...,98],u[...,99]+v[...,100],u[...,100]+v[...,99],
                    u[...,101]-v[...,101],u[...,102]-v[...,102],u[...,103]-v[...,103],
                    u[...,90]-v[...,90]],axis=-1)
    if group.startswith('duelo'):return np.concatenate((rates,extra),axis=-1)
    return np.concatenate((x[...,:11],force,reverse,extra),axis=-1)

def stat_features(x,layout,group):
    if group=='general':return x[...,:11]
    if group=='balance':return adjusted(x,group)
    if group=='ritmo':
        n=(x.shape[-1]-11)//2
        u,v=x[...,11:11+n],x[...,11+n:]
        # Producción y concesiones del rival para cada estadística.
        idx=np.r_[0:7,28:34];other=np.r_[7:14,34:40]
        return np.concatenate((x[...,:11],u[...,idx]+v[...,other],u[...,other]+v[...,idx],
                                u[...,106:117]+v[...,117:128]),axis=-1)
    return layout(x,group)

def tune_stats(dates,x,y,before,layout):
    days=np.unique(dates[dates<before])
    specs=[('todo',3.)]+[(name,p) for name in ['general','base','ritmo','balance','todo'] for p in [.15,.65,2.,7.]]
    losses=np.zeros((len(specs),y.shape[-1]))
    if len(days)<12:return [[specs[0]] for _ in range(y.shape[-1])]
    for test in np.array_split(days[len(days)//2:],4):
        tr,va=dates<test[0],np.isin(dates,test)
        if tr.sum()<35:continue
        for i,(g,p) in enumerate(specs):
            u=stat_features(x,layout,g)
            model=fit(u[tr],y[tr],u.shape[-1],p)
            pred=apply(model,u[va])
            err=pred-y[va]
            losses[i]+=(abs(err)+.08*err**2/(.5+y[tr].mean((0,1)))).sum((0,1))
    # Promediar los tres mejores ajustes para cada variable.
    return [[specs[i] for i in order[:3]] for order in np.argsort(losses.T,axis=1,kind='stable')]

def fit_stats(x,y,specs,layout):
    groups={}
    for col,chosen in enumerate(specs):
        if col in (0,9):continue
        for k in chosen:groups.setdefault(tuple(k),[]).append(col)
    models=[]
    for (g,p),cols in groups.items():
        u=stat_features(x,layout,g)
        models.append((g,cols,fit(u,y[:,:,cols],u.shape[-1],p)))
    return models

def predict_stats(models,x,layout):
    pred=np.zeros((*x.shape[:-1],10))
    counts=np.zeros(10)
    for g,cols,m in models:
        pred[...,cols]+=apply(m,stat_features(x,layout,g))
        counts[cols]+=1
    return pred/np.maximum(1,counts)
