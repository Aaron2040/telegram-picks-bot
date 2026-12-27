"""Puntuación emparejada. Sin entrenamiento ni cambios en V2."""
from datetime import datetime, timezone
import json
import numpy as np
from . import especialistas as s
from .progresivo import load_inputs
from ..x62.cobertura import current
from ..x6.comparar import baseline
from .. import capas, registro as r


def read_panel():
    s.check(r.flags()['simulacion'] and r.flags()['calibrar'] and not r.flags()['goles']
            and not r.flags()['top3'],'V2 no coincide con la referencia prevista')
    keys,y=load_inputs()
    archive=current()
    panel=json.loads(r.V2.read_bytes())
    seals=json.loads((s.HERE/'emisiones.json').read_bytes())
    path=s.PRIVATE/'progresivos/predicciones.npz'
    s.check(s.digest(path)==seals['sha256'],'Previsiones distintas')
    for src,h in seals['huellas'].items():
        s.check(s.digest(s.HERE/src)==h,'Código o cortes distintos')
    with np.load(path,allow_pickle=False) as z:
        np.testing.assert_array_equal(z['keys'],np.asarray(keys,str))
        pred,alpha=z['p'],z['alpha']
    ix=[i for i,k in enumerate(keys) if k[2]>=2]
    rows=[keys[i] for i in ix]
    s.check(len(rows)==1320 and set(rows)==archive.keys(),'Muestras no emparejadas')
    actual=y[ix]
    reference=[]
    control=np.zeros(3,int)
    for k,t in zip(rows,actual):
        game=archive[k]
        key=game['key']
        v=panel['juegos'][key]
        s.check(v['hasta']<v['corte']==k[0],'Corte incorrecto')
        np.testing.assert_equal(t[:,0],[x[0] for x in game['real']])
        prob,top,mu=baseline(k,'V2',game,v,panel['extras'].get(key))
        hit=np.all(top==t[:,0],axis=1)
        control+=[prob.argmax()==int(1-np.sign(t[0,0]-t[1,0])),hit[0],hit.any()]
        reference.append((prob,mu))
    np.testing.assert_equal(control,[727,125,370])
    return rows,actual,np.stack([z[1] for z in reference]),np.stack([z[0] for z in reference]),pred[ix],alpha[ix]


def apply(base,raw):
    active=np.isfinite(raw).all(axis=1)
    estimated=np.where(active[:,None,:],raw,base)
    estimated[:,:,2]=np.maximum(estimated[:,:,2],estimated[:,:,0])
    estimated[:,:,1]=np.maximum(estimated[:,:,1],estimated[:,:,2])
    for j,limit in ((8,estimated[:,:,1]-estimated[:,:,2]),(9,estimated[:,::-1,2])):
        estimated[:,:,j]=np.where(active[:,j,None],np.minimum(estimated[:,:,j],limit),base[:,:,j])
    np.testing.assert_equal(estimated[:,:,[0,6]],base[:,:,[0,6]])
    np.testing.assert_allclose(estimated[:,:,10].sum(1),100)
    return estimated,active


def v2_losses(base,p,y):
    # Marginales analíticas de tools/lab_v2.simulate. El gol alineado no es Poisson puro.
    losses=np.full_like(base,np.nan)
    goal=np.array([capas.align(capas.poisson(x[:,0]),probs) for x,probs in zip(base,p)])
    pm=np.stack([goal.sum(2),goal.sum(1)],axis=1)
    for j in (1,2):
        extra=(y[:,:,j,None]-np.arange(24))
        rate=(base[:,:,j]-base[:,:,0])[:,:,None]
        terms=np.exp(-s.nll(np.maximum(0,extra),rate))
        mass=np.sum(pm*np.where(extra>=0,terms,0),axis=2)
        losses[:,:,j]=-np.log(np.maximum(mass,1e-15))
    for j in (3,4,5,7,8,9):
        mu=base[:,:,j]
        if j==9:
            mu=base[:,::-1,2]-base[:,::-1,0]
        if j==8:
            mu=np.minimum(mu,base[:,:,1]-base[:,:,2])
        losses[:,:,j]=s.nll(y[:,:,j],mu)
    return losses


def metrics(base,estimated,active,p,y,alpha):
    old=v2_losses(base,p,y)
    out={}
    for j,name in enumerate(s.FIELDS):
        ok=np.isfinite(base[:,:,j]+estimated[:,:,j]+y[:,:,j]).all(1)
        values={}
        for metric in ('exactos','MAE'):
            def measure(mu):
                a=mu[:,:,j]
                b=y[:,:,j]
                diff=(np.floor(a+.5)==np.floor(b+.5)) if metric=='exactos' else abs(a-b)
                return diff.mean(1)
            values[metric]=(measure(base),measure(estimated))
        if j in s.COUNTS:
            new=np.full_like(y[:,:,j],np.nan)
            for a in np.unique(alpha[:,j]):
                mask=alpha[:,j]==a
                new[mask]=s.nll(y[mask,:,j],estimated[mask,:,j],a)
            if j!=11:
                values['logloss']=(old[:,:,j].mean(1),np.where(active[:,j],new.mean(1),old[:,:,j].mean(1)))
            pois=s.nll(y[:,:,j],estimated[:,:,j]).mean(1)
            values['NB_vs_Poisson_X73']=(pois,new.mean(1))
        out[name]=(ok,active[:,j],values)
    core=[out[s.FIELDS[j]] for j in s.CORE]
    ok=np.logical_and.reduce([z[0] for z in core])
    s.check(ok.all(),'Nueve campos incompletos')
    hit=np.array([z[2]['exactos'] for z in core]).mean(0)
    out['nueve']=(ok,np.zeros_like(ok),{'exactos':hit})
    return out


def bootstrap(a,b,dates):
    days,idx=np.unique(dates,return_inverse=True)
    n=len(days)
    weights=np.random.default_rng(2627).multinomial(n,np.full(n,1/n),size=10000)
    dist=(weights @ np.bincount(idx,weights=b-a))/(weights @ np.bincount(idx))
    return np.quantile(dist,[.025,.975])


def summary(keys, out):
    dates=np.array([k[0] for k in keys])
    leagues=np.array([k[1] for k in keys])
    for lg in ['Total',*sorted(set(leagues))]:
        selected=np.ones(len(keys),bool) if lg=='Total' else leagues==lg
        for label,(ok,active,values) in out.items():
            mask=selected&ok
            for group,subset in [('todos',mask),('aplicado',mask&active)]:
                n=int(subset.sum())
                if not n or (group=='aplicado' and n==int(mask.sum()) and 'NB_vs_Poisson_X73' not in values):
                    continue
                for metric,(v,z) in values.items():
                    if metric=='NB_vs_Poisson_X73' and group=='todos':
                        continue
                    a,b=v[subset],z[subset]
                    s.check(np.isfinite(a+b).all(),'Métrica ausente')
                    lo,hi=bootstrap(a,b,dates[subset])
                    count=n*(18 if label=='nueve' else 2)
                    yield dict(liga=lg,objetivo=label,grupo=group,metrica=metric,
                        referencia='Poisson_X73' if metric=='NB_vs_Poisson_X73' else 'V2',
                        partidos=n,fechas=len(set(dates[subset])),aplicados=int((subset&active).sum()),
                        observaciones=count,base=a.mean(),x73=b.mean(),delta=(b-a).mean(),
                        ic025=lo,ic975=hi,aciertos_base=round(count*a.mean()) if metric=='exactos' else '',
                        aciertos_x73=round(count*b.mean()) if metric=='exactos' else '')


def main():
    s.check(not (s.HERE/'comparacion.csv').exists(),'La comparación ya está cerrada')
    keys,y,base,p,raw,alpha=read_panel()
    pred,active=apply(base,raw)
    rows=list(summary(keys,metrics(base,pred,active,p,y,alpha)))
    s.write(s.HERE/'comparacion.csv',rows)
    s.save(s.HERE/'huellas.json',dict(utc=datetime.now(timezone.utc).isoformat(),
        huellas={k:s.digest(s.HERE/k) for k in ['comparar.py','comparacion.csv','emisiones.json']}))
    for row in rows:
        if row['liga']=='Total' and row['grupo']=='todos' and row['metrica']=='exactos':
            print(row['objetivo'],row['partidos'],row['aplicados'],row['aciertos_base'],row['aciertos_x73'])


if __name__=='__main__':
    main()
