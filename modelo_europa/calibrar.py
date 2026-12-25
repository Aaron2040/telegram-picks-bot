"""Calibración de goles con proyecciones de cortes anteriores, sin resultados de diciembre."""
import itertools,json,math
from pathlib import Path
import numpy as np
from entrenar import apply,PACE

IDENTITY=(0.,1.,1.,0.)
def adjust(goals,base,spec):
    # Mezcla en escala logarítmica. Distinguir ritmo, desequilibrio y localía.
    w,tempo,gap,home=spec
    if tuple(spec)==IDENTITY:return goals
    z=np.log(goals)*(1-w)+np.log(base)*w
    center=z.mean(axis=-1,keepdims=True)
    return np.exp(np.log(1.38)+(center-np.log(1.38))*tempo+(z-center)*gap+home*np.array([1.,-1.]))

def parameters(a):
    p=a.OUT.parent/'calibracion_2627.json'
    if a.SEASON!='2627' or not p.exists():return None
    return json.loads(p.read_bytes())

def train(a):
    cutoff='2026-12-05'
    dates,X,Y,_,_=a.inputs()
    days=np.unique(dates[dates<cutoff])
    outputs=[]
    for block in np.array_split(days[len(days)//2:],4):
        cut=block[0]
        tr=dates<cut
        va=np.isin(dates,block)
        grid,n,_=a.tune_scores(dates,X,Y,cut)
        assert max(dates[tr])<min(dates[va]) and max(dates[va])<cutoff
        mu=[]
        for group,pen in [('base',.35)]+grid:
            data=a.layout(X,group)
            gm=a.goal_fit(data[tr],Y[tr],group,pen)
            mu.append(apply(gm,data[va])[:,:,0])
        outputs.append((mu[0],np.mean(mu[1:],axis=0),Y[va,:,0]))
    base,experiment,real=[np.concatenate(v,axis=0) for v in zip(*outputs)]
    possibilities=np.array(list(itertools.product(range(6),repeat=2)))
    correction=np.array([math.lgamma(PACE+i+j)-math.lgamma(PACE)-(i+j)*math.log(PACE)
                         -math.lgamma(i+1)-math.lgamma(j+1) for i,j in possibilities])
    candidates=[]
    for spec in itertools.product([0.,.25,.5,.75],[1.,.75,1.25],[1.,.8,1.2,1.4],[0.,-.06,.06]):
        mu=adjust(experiment,base,spec)
        loss=a.score_loss(mu,real)
        lp=-a.score_loss(np.repeat(mu,len(possibilities),0),np.tile(possibilities,(len(real),1))).reshape(len(real),-1)+correction
        top=np.argsort(-lp,axis=1)[:,:3]
        ok=(possibilities[top]==real[:,None,:]).all(-1).any(1)
        # El error logarítmico evita optimizar solo el orden de tres marcadores.
        w,t,g,h=spec
        penalty=.008*w*w+.03*(t-1)**2+.04*(g-1)**2+.9*h*h
        costs=loss-.55*ok+penalty
        candidates.append((costs,spec,int(ok.sum()),float(loss.mean())))
    # Evaluación progresiva del selector de ajustes, sin escoger con el bloque siguiente.
    starts=np.cumsum([0]+[len(t[0]) for t in outputs])
    nested=[]
    for left,right in zip(starts[1:-1],starts[2:]):
        selected=min(candidates,key=lambda c:float(c[0][:left].mean()))
        nested.append(dict(n=int(right-left),ajuste=selected[1],mejora=float((candidates[0][0][left:right]-selected[0][left:right]).mean())))
    best=min(candidates,key=lambda c:float(c[0].mean()))
    data=dict(antes_de=cutoff,ajuste=best[1],configuraciones=len(candidates),desarrollo=len(real),
              previo=candidates[0][2],entrenamiento=best[2],bloques=nested)
    print(data)
    (a.OUT.parent/'calibracion_2627.json').write_text(json.dumps(data),encoding='utf8')
if __name__=='__main__':
    import actual
    train(actual)
