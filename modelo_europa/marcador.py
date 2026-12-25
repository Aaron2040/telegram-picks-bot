"""Estimación de goles por equipo con validación por fecha y liga, antes del partido."""
import math
import numpy as np
if __package__:
    from .entrenar import PACE, DOM_SD, fit, apply
else:
    from entrenar import PACE, DOM_SD, fit, apply

def features(x, family):
    """Por cada lado, emparejar producción previa y concesiones del contrario."""
    # Identificador de local + diez ligas. Cada perspectiva incluye forma,
    # 14 señales del contexto y 22 atributos ajustados por adversario.
    i=11
    n=(x.shape[-1]-i)//2
    u,v=x[...,i:i+n],x[...,i+n:]
    assert n==128
    def chances(t, defense):
        j=7 if defense else 0
        k=13 if defense else 0
        def signal(offset):
            g,s,tgt=np.moveaxis(t[...,offset:offset+3],-1,0)
            return .35*g+.11*s*.22+.32*tgt*.43
        return .6*signal(j)+.2*signal(14+j)+.2*signal(52+k)
    # Estimaciones de ataque y defensa ajustadas por nivel de los rivales.
    attack=u[...,106:117]+v[...,117:128]
    against=v[...,106:117]+u[...,117:128]
    factors=[chances(u,0),chances(v,1),chances(v,0),chances(u,1),
        attack[...,0],against[...,0],u[...,91]-v[...,91],u[...,32]-v[...,32]]
    if family!='forma':
        factors.extend([u[...,92]+v[...,93], v[...,92]+u[...,93],
            u[...,98]-v[...,98],u[...,97]-v[...,97],u[...,90]-v[...,90],
            u[...,101]-v[...,101],u[...,104]-v[...,104],u[...,95]-v[...,95]])
    if family=='defensa':
        factors.extend([u[...,106],u[...,117],v[...,106],v[...,117],
            attack[...,1],against[...,1],u[...,88],v[...,89]])
    return np.stack(factors,-1)

def train(x,y,family,penalty):
    # Estimar la localía y el nivel goleador de la liga de forma parcial con los
    # goles ya conocidos. El modelo no penaliza la localía junto con la forma.
    league=x[:,0,1:11]
    goals=y[:,:,0]
    means=np.maximum(goals.mean(0),.01)
    rates=(league.T@goals+36*means)/(league.sum(0)[:,None]+36)
    z=features(x,family)
    model=fit(z,(goals/(league@rates))[...,None],z.shape[-1],penalty)
    offset=np.log((league@rates).mean(0)/((league@rates)*apply(model,z)[...,0]).mean(0))
    return family,rates,model,offset

def estimate(model,x,tempo,contrast):
    family,rates,m,offset=model
    relative=np.log(apply(m,features(x,family))[...,0])+offset
    center=relative.mean(-1,keepdims=True)
    return (x[...,0,1:11]@rates)*np.exp(center*tempo+(relative-center)*contrast)

def distribution(mu):
    # Integrar los mismos factores de ritmo y dominio que en simulate,
    # sin que el azar de una simulación decida los hiperparámetros.
    points,w=np.polynomial.hermite.hermgauss(12)
    dom=points*np.sqrt(2)*DOM_SD
    lam=mu[:,None,:]*np.exp(dom[:,None]*np.array([1.,-1.])-DOM_SD**2/2)
    grid=np.array([(h,a) for h in range(7) for a in range(7)])
    r=grid.sum(1)
    c=np.array([math.lgamma(PACE+h+a)-math.lgamma(PACE)-(h+a)*math.log(PACE)
                 -math.lgamma(h+1)-math.lgamma(a+1) for h,a in grid])
    logp=grid@np.log(lam).swapaxes(-2,-1)-(PACE+r[:,None])*np.log1p(lam.sum(-1)[:,None,:]/PACE)
    probs=np.exp(logp+c[:,None])@(w/np.sqrt(np.pi))
    return grid,probs

def select(dates,x,y,before,loss):
    """No se usa el número de 1-1 para elegir un ganador. Se conserva como diagnóstico."""

    days=np.unique(dates[dates<before])
    if len(days)<20:return None
    folds=[]
    for val in np.array_split(days[len(days)//3:],6):
        tr=dates<val[0]
        va=np.isin(dates,val)
        if tr.sum()>=75:folds.append((tr,va))
    if len(folds)<3:return None
    labels=np.concatenate([y[va,:,0] for _,va in folds])
    rows=[]
    for family in ['forma','contexto','defensa']:
        for penalty in (.18,.65,1.5,3.):
            fitted=[(train(x[tr],y[tr],family,penalty),x[va]) for tr,va in folds]
            for tempo in (.7,1.,1.3):
                for contrast in (.9,1.15,1.4):
                    mu=np.concatenate([estimate(m,t,tempo,contrast) for m,t in fitted])
                    grid,p=distribution(mu)
                    top=grid[np.argsort(-p,axis=1)[:,:3]]
                    hits=np.all(top==labels[:,None,:],axis=-1)
                    exact=hits[:,0].mean()
                    three=hits.any(1).mean()
                    log=loss(mu,labels).mean()
                    rows.append(dict(spec=(family,penalty,tempo,contrast),cost=float(log-.65*exact-.35*three),
                         top1=int(hits[:,0].sum()),top3=int(hits.sum()),n=len(labels),
                         uno_uno=int((top[:,0]==1).all(1).sum()),loss=float(log)))
    rows.sort(key=lambda x:x['cost'])
    return dict(antes_de=str(before),bloques=len(folds),configuraciones=len(rows),**rows[0])
