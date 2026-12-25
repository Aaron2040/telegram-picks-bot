"""M2.5, MAH, MAM y dos regresiones cronológicas sobre V2. Ensayo privado."""
from collections import Counter,defaultdict
import json,math,sys,hashlib
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PRIV=HERE/'privado'
sys.path.insert(0,str(ROOT))
from modelo_europa.v2.paso15 import capas as c,cuotas

I,J=np.indices((24,24))
MARKETS=('M2.5','MAH','MAM')
FACTORS=('F1','F2')
LABELS=('1X2','top1','top3','ll','rps','ll_goles')
def check(ok,message):
    if not ok:raise ValueError(message)

def settlement(name,line):
    if name=='M2.5':win=I+J>2.5
    elif name=='MAM':win=(I>=1)&(J>=1)
    elif name=='MAH':
        if line is None or not math.isfinite(line) or not (line*4).is_integer():raise ValueError('Línea asiática')
        lo=math.floor(2*line)/2
        hi=math.ceil(2*line)/2
        dif=I-J
        return ((dif+lo>0).astype(float)+(dif+hi>0))/2,((dif+lo<0).astype(float)+(dif+hi<0))/2
    else:raise KeyError(name)
    return win.astype(float),(~win).astype(float)

def fair(mat,win,loss):
    return float((mat*win).sum()/(mat*(win+loss)).sum())

def project(mat,name,line,q):
    check(0<q<1,'Precio inválido')
    win,loss=settlement(name,line)
    old=fair(mat,win,loss)
    t=.8*old+.2*q
    if abs(old-t)<1e-15:return mat.copy()
    if name!='MAH':
        out=mat*(win*(t/old)+loss*((1-t)/(1-old)))
    else:
        # Restricción E[(1-t)W - tL]=0. Incluye devoluciones y medias liquidaciones.
        z=(1-t)*win-t*loss
        unique,idx=np.unique(z.ravel(),return_inverse=True)
        mass=np.bincount(idx.ravel(),weights=mat.ravel())
        left,right=-96.,96.
        for _ in range(56):
            mid=(left+right)/2
            if (mass*np.exp(mid*unique))@unique<0:left=mid
            else:right=mid
        out=mat*np.exp(.5*(left+right)*z)
    out=out/out.sum()
    check(abs(fair(out,win,loss)-t)<1e-10,'Precio no reproducible')
    return out

def signs(mat):
    return np.bincount(c.MASK.ravel(),weights=mat.ravel(),minlength=3)

def init(base):
    score=c.poisson(base['mu'])
    sim=c.align(score,np.array(base['p']))
    check([list(k) for k in c.leading(score,3)]==base['top'],'Referencia distinta del panel')
    check(np.allclose(signs(sim),base['p'],atol=1e-12,rtol=0),'Calibración')
    return score,sim

def estimate(past):
    # Una variable, exposición de goles de V2 y coeficiente regularizado.
    y=np.array([x[0] for x in past],float).ravel()
    mu=np.array([x[1] for x in past],float).ravel()
    f=np.array([x[2] for x in past],float).ravel()
    center=f.mean()
    scale=f.std()
    if scale<1e-10:return None
    z=(f-center)/scale
    beta=0.
    for _ in range(50):
        fitted=mu*np.exp(beta*z)
        step=((fitted-y)@z+12*beta)/(fitted@(z*z)+12)
        beta-=step
        if abs(step)<1e-10:break
    check(np.isfinite(beta) and abs(step)<1e-8,'Convergencia')
    return float(beta),float(center),float(scale)

def factor_fit(rows,name):
    models={}
    used={}
    training=[x for x in rows if name in x['features']]
    for x in training:
        k=x['day'],x['lg'],x['w']
        if k not in models:
            allowed=[g for g in training if g['day']<x['day'] and (g['lg']!=x['lg'] or g['w']<x['w'])]
            if len(allowed)<100:continue
            fit=estimate([(g['y'],g['base']['mu'],g['features'][name]) for g in allowed])
            if fit is None:continue
            models[k]=(max(g['day'] for g in allowed),len(allowed),fit)
        latest,n,fit=models[k]
        check(latest<x['day'] and x['latest']<x['day'],'Corte temporal')
        used[x['id']]=dict(latest=latest,n=n,fit=fit)
    return used

def adjusted(base,feature,params):
    beta,center,scale=params
    z=(np.asarray(feature)-center)/scale
    return np.array(base['mu'])*np.exp(beta*z)

def predict(x,trained):
    score,sim=init(x['base'])
    out={'V2':(score,np.array(x['base']['p']))}
    for name,(q,line) in x['offers'].items():
        out[name]=(project(score,name,line,q),signs(project(sim,name,line,q)))
    for name in FACTORS:
        fit=trained[name].get(x['id'])
        if fit:
            mu=adjusted(x['base'],x['features'][name],fit['fit'])
            revised=c.poisson(mu)
            # La simulación y el marcador se inclinan con la misma razón de verosimilitud.
            tilted=revised*(np.asarray(x['base']['p'])/signs(score))[c.MASK]
            out[name]=revised,signs(tilted/tilted.sum())
    return out

def grade(pred,y):
    mat,p=pred
    y=tuple(y)
    ix=0 if y[0]>y[1] else 1 if y[0]==y[1] else 2
    top=c.leading(mat,3)
    check(abs(p.sum()-1)<1e-12 and min(p)>0 and abs(mat.sum()-1)<1e-12,'Probabilidades')
    return np.array([np.argmax(p)==ix,y==top[0],y in top,*cuotas.score(p,ix),-math.log(mat[y])],float)

def summary(rows,name,common=False):
    sample=[x for x in rows if name in x['scores'] and (not common or all(k in x['scores'] for k in MARKETS))]
    days=[x['day'] for x in sample]
    dates,ids=np.unique(days,return_inverse=True)
    a,b=(np.vstack([x['scores'][k] for x in sample]) for k in ('V2',name))
    d=b-a
    weights=np.bincount(ids.ravel())
    sums=np.zeros((len(dates),len(LABELS)))
    np.add.at(sums,ids.ravel(),d)
    rng=np.random.default_rng(2627)
    draws=rng.multinomial(len(dates),np.ones(len(dates))/len(dates),size=10000)
    deltas=(draws@sums)/(draws@weights)[:,None]
    ci=np.percentile(deltas,[2.5,97.5,.25,99.75],axis=0)
    metrics={}
    for i,k in enumerate(LABELS):
        metrics[k]=dict(base=float(a[:,i].mean()),ensayo=float(b[:,i].mean()),delta=float(d[:,i].mean()),
                        ic95=ci[:2,i].tolist(),ic995=ci[2:,i].tolist())
        if i<3:
            metrics[k].update(antes=int(a[:,i].sum()),despues=int(b[:,i].sum()),
            ganados=int((d[:,i]>0).sum()),perdidos=int((d[:,i]<0).sum()))
    league={}
    for l in sorted({x['lg'] for x in sample}):
        idx=np.array([x['lg']==l for x in sample])
        league[l]=[int(idx.sum()),*a[idx,:3].sum(axis=0).astype(int).tolist(),*b[idx,:3].sum(axis=0).astype(int).tolist()]
    return dict(n=len(sample),dias=len(dates),inicio=min(days),fin=max(days),ligas=league,metricas=metrics)

def save(path,obj):
    with path.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=2)
def run():
    if (HERE/'evaluacion.json').exists():raise SystemExit('Ensayo cerrado')
    rows=json.loads((PRIV/'muestra.json').read_bytes())
    fitted={n:factor_fit(rows,n) for n in FACTORS}
    audit=[]
    for x in rows:
        forecasts=predict(x,fitted)
        x['scores']={k:grade(value,x['y']) for k,value in forecasts.items()}
        audit.append(dict(id=x['id'],dia=x['day'],previsiones={k:dict(p=p.tolist(),top=c.leading(mat,3)) for k,(mat,p) in forecasts.items()}))
    base=np.vstack([x['scores']['V2'] for x in rows])
    check(len(rows)==1320 and list(base[:,:3].sum(0))==[727,125,370],'Aciertos de referencia')
    check(abs(base[:,3].mean()-.9683610224784338)<1e-11,'Pérdida de referencia')
    final={n:summary(rows,n) for n in MARKETS+FACTORS}
    same={n:summary(rows,n,True) for n in MARKETS}
    for n,model in fitted.items():
        final[n]['cortes']=len({(g['lg'],g['day'],g['w']) for g in rows if g['id'] in model})
        final[n]['beta_mediana']=float(np.median([r['fit'][0] for r in model.values()]))
        x=[(r['y'],r['base']['mu'],r['features'][n]) for r in rows if n in r['features']]
        final[n]['ajuste_final_sin_activar']=dict(n=len(x),beta_centro_escala=estimate(x),hasta=max(r['day'] for r in rows if n in r['features']))
    save(PRIV/'modelos_por_fecha.json',fitted)
    save(PRIV/'auditoria.json',audit)
    save(HERE/'evaluacion.json',dict(fecha=datetime.now(timezone.utc).isoformat(),todos=final,comunes=same))
    for group in (final,same):
        for n,g in group.items():
            print(n,g['n'],g['dias'],g['inicio'],g['fin'])
            for k,t in g['metricas'].items():
                if k not in ('1X2','top3','ll'):continue
                print(k,t.get('antes',''),t.get('despues',''),*[round(t[a],6) for a in ['base','ensayo']],np.round(t['ic95'],6))

if __name__=='__main__':run()
