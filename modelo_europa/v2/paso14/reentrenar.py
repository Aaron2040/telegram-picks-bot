"""Pruebas separadas sobre las dos ramas congeladas. Solo utilizan partidos previos."""
from pathlib import Path
import numpy as np
from datetime import date
import json,math,csv
from collections import defaultdict
from combinar import load,write,OUT,PREV,HERE,identity

def inputs():
    arr=np.load(PREV/'resultados/modelos.npz',allow_pickle=False)
    d=load(HERE.parents[1]/'salida/temporada_2627.json')
    ids=[(lg,dt,int(w),*teams) for lg,dt,w,teams in zip(arr['liga'],arr['fecha'],arr['jornada'],arr['equipos'])]
    games=d['games']+d['historial']
    real={identity(g):g for g in games if g.get('real')}
    rows=[real[k] for k in ids]
    y=arr['real'];mu=arr['V2_panel_goles'];p=arr['V2_uefa_prob']
    assert np.array_equal(y,np.asarray([g['real'] for g in rows])[:,:,0])
    return rows,real,y,mu,p

def features(rows,real,mu,p):
    histories=defaultdict(list)
    for g in real.values():
        d=date.fromisoformat(g['fecha']).toordinal()
        for j,t in enumerate(('local','visita')):
            stats=np.array(g['real'],float)[::1-2*j]
            histories[g['liga'],g[t]].append((g['fecha'],g['jornada'],d,stats))
    out=[]
    for i,g in enumerate(rows):
        teams=[]
        for t in ('local','visita'):
            h=sorted([r for r in histories[g['liga'],g[t]] if r[0]<g['fecha'] and r[1]<g['jornada']],key=lambda r:r[0])[-10:]
            if not h:teams.append(np.zeros(6));continue
            stats=np.array([r[3] for r in h])
            w=2.**(-np.arange(len(h))[::-1]/5)
            s=(w[:,None,None]*stats).sum(0)/(w.sum()+4)
            delta=s[0]-s[1]
            rest=max(0,7-(date.fromisoformat(g['fecha']).toordinal()-h[-1][2]))/7
            teams.append(np.array([delta[0],delta[1]/6,delta[2]/2,delta[3]/3,
                w@(stats[:,0,0]==stats[:,1,0])/(w.sum()+4)-.16,rest]))
        a,b=teams
        out.append(np.r_[1,mu[i].sum()-2.8,mu[i,0]-mu[i,1],abs(mu[i,0]-mu[i,1])-.65,
                        a-b,a[4]+b[4],a[5]+b[5]])
    return np.clip(out,-2.5,2.5)

def fit(x,y,base,pen,logit):
    b=np.zeros(x.shape[1])
    offset=np.log(base/(1-base)) if logit else np.log(base)
    for _ in range(20):
        raw=np.exp(np.clip(offset+x@b,-12,10))
        pred=raw/(1+raw) if logit else raw
        var=pred*(1-pred) if logit else pred
        step=np.linalg.solve((x.T*var)@x+np.eye(len(b))*pen,x.T@(pred-y)+pen*b)
        b-=step
        if np.max(abs(step))<1e-8:break
    return b

def learn(x,y,mu,p,idx,pen):
    draw=y[:,0]==y[:,1]
    wins=idx&~draw
    return np.stack([fit(x[idx],y[idx,i],mu[idx,i],pen,False) for i in (0,1)]+[
        fit(x[idx],draw[idx].astype(float),p[idx,1],pen,True),
        fit(x[wins],(y[wins,0]>y[wins,1]).astype(float),p[wins,0]/(1-p[wins,1]),pen,True)])

def apply(mu,p,delta):
    def adjust(q,inc):
        return q/(q+(1-q)*np.exp(-inc))
    goals=mu*np.exp(delta[:,:2])
    draw=adjust(p[:,1],delta[:,2])
    win=adjust(p[:,0]/(1-p[:,1]),delta[:,3])
    return goals,np.c_[(1-draw)*win,draw,(1-draw)*(1-win)]

def evaluate(y,mu,p):
    axis=np.arange(14)
    logpmf=np.log(mu[:,:,None])*axis-mu[:,:,None]-np.array([math.lgamma(i+1) for i in axis])
    lp=(logpmf[:,0,:,None]+logpmf[:,1,None,:]).reshape(len(y),-1)
    code=y[:,0]*14+y[:,1]
    top=np.argsort(-lp,axis=1,kind='stable')[:,:3]
    sign=1+np.sign(y[:,1]-y[:,0])
    return np.array([(top==code[:,None]).any(1),np.argmax(p,axis=1)==sign,
                     -lp[np.arange(len(y)),code],-np.log(p[np.arange(len(y)),sign])]).T

def main():
    rows,real,y,mu,p=inputs()
    x=features(rows,real,mu,p)
    dates=np.array([g['fecha'] for g in rows])
    weeks=np.array([g['jornada'] for g in rows])
    leagues=np.array([g['liga'] for g in rows])
    blocks=defaultdict(list)
    for i,d in enumerate(dates):blocks[d[:7],leagues[i],weeks[i]].append(i)
    cases={'V2 combinada':evaluate(y,mu,p)}
    full={}
    for name,k in [('calibración',4),('forma y remates',12)]:
        for pen in [40,160,640]:
            delta=np.zeros((len(rows),4))
            for (month,lg,wk),ids in blocks.items():
                idx=(dates<month+'-01')&((leagues!=lg)|(weeks<wk))
                if idx.sum()<120:continue
                assert not idx[ids].any()
                b=learn(x[:,:k],y,mu,p,idx,pen)
                delta[ids]=np.clip(x[ids,:k]@b.T,-.45,.45)
            tag=f'{name} {pen}'
            cases[tag]=evaluate(y,*apply(mu,p,delta))
            full[tag]=learn(x[:,:k],y,mu,p,np.ones(len(y),bool),pen)
    report=[]
    valid=(dates<'2026-12-01')&(dates>='2026-09-01')
    hold=dates>='2026-12-01'
    for tag,m in cases.items():
        for title,idx in [('J2 en adelante',np.ones(len(rows),bool)),('Septiembre a noviembre',valid),('Diciembre',hold)]:
            a=m[idx]
            report.append(dict(ajuste=tag,muestra=title,n=len(a),top3=int(a[:,0].sum()),signo=int(a[:,1].sum()),
                               perdida_marcador=a[:,2].mean(),perdida_signo=a[:,3].mean()))
    chosen=[min(cases,key=lambda k:cases[k][valid,col].mean()) for col in (2,3)]
    print('Selección antes de diciembre',chosen)
    for entry in report:
        if entry['ajuste'] in chosen+['V2 combinada'] and entry['muestra']!='Septiembre a noviembre':print(entry)
    write(OUT/'ensayos.json',dict(elegidos=chosen,ajustes=full,metricas=report))
    with (OUT/'ensayos.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(report[0]),delimiter=';')
        w.writeheader();w.writerows(report)

if __name__=='__main__':main()
