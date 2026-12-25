"""Evaluación local del corte 22-12. Ejecutar con Python 3.12 desde la raíz del proyecto."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import csv, datetime as dt, hashlib, json, math, sys
from collections import Counter, defaultdict
from itertools import product
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(HERE.parent/'paso8')]
from modelo_europa.v2.goles_zip import Modelo
from modelo_europa.previa_sim import reconcile
import novedades as nv
OUT=HERE/'resultados'
P9=HERE.parent/'paso9'/'resultados'
OUT.mkdir(exist_ok=True)
FREEZE=(dt.date.fromisoformat(nv.FREEZE)+dt.timedelta(days=1)).isoformat()
GRID=list(product((150,365,600),(6,12,25),(.25,.5,.8),(.5,.75,.9,1.)))
START=GRID.index((365,12,.5,.75))
def dump(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist()),encoding='utf8')
def table(name,rows,sep=';'):
    rows=list(rows)
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),delimiter=sep)
        w.writeheader();w.writerows(rows)
def data():
    ms=nv.matches()
    games=sorted([m for m in ms if m.panel and m.week>=2],key=lambda m:(m.score is None,m.day,m.league,m.clubs))
    n=sum(m.score is not None for m in games)
    vs=nv.read(P9/'panel.json')
    assert len(games)==len(set(m.panel['key'] for m in games))==len(vs['juegos']) and n==1320
    rows=[vs['juegos'][m.panel['key']] for m in games]
    hyb=[m.panel.get('movil') or m.panel.get('hibrido') or m.panel for m in games]
    assert all(h is m.panel['movil'] for h,m in zip(hyb[:n],games[:n]))
    for m,v,h in zip(games,rows,hyb):
        assert (m.day,m.league,m.week,m.panel['local'],m.panel['visita'])==tuple(v[k] for k in ('fecha','liga','jornada','local','visita'))
        assert v['corte']==min(m.day,FREEZE) and max(v['hasta'],h.get('hasta') or '')<v['corte']
    return ms,games,n,vs,rows,hyb

def solve(z,lg,cut,week,targets):
    # Misma verosimilitud que goles_zip.Modelo. Se reutilizan las matrices por corte.
    prev=[r for r in z.partidos[lg] if cut-1100<=r[0]<cut and r[5]<week]
    assert len(prev)>=30
    clubs=sorted({t for r in prev for t in r[1:3]})
    k=len(clubs);idx={t:i for i,t in enumerate(clubs)}
    home=np.tile([1,0],len(prev))
    atk=np.array([idx[t] for r in prev for t in r[1:3]])
    defe=atk.reshape(-1,2)[:,::-1].ravel()
    x=np.column_stack([np.ones(len(atk)),home,np.eye(k)[atk],np.eye(k)[defe]])
    y=np.array([r[3:5] for r in prev],float).ravel()
    delta=np.repeat(np.array([cut-r[0] for r in prev]),2)
    q=y.copy()
    withshots=[(i,z.remates[lg,r[0],r[1],r[2]]) for i,r in enumerate(prev) if (lg,r[0],r[1],r[2]) in z.remates]
    if withshots:
        ii=np.array([i for i,_ in withshots])[:,None]*2+[0,1]
        sh=np.stack([s for _,s in withshots])
        q[ii]=sh@([.25,.75]* (y[ii].sum()/np.maximum(1,sh.sum((0,1)))))
    prevyear={t for r in z.partidos[lg] if z.inicio-380<=r[0]<z.inicio for t in r[1:3]}
    a=np.array([.1 if t not in prevyear else 0 for t in clubs])
    prior=np.r_[0,0,-a,a]
    samples=[]
    for half,ridge,shot in dict.fromkeys(t[:3] for t in GRID):
        w=2.**(-delta/half)
        pen=np.r_[0,0,np.full(2*k,ridge)]
        yt=(1-shot)*y+shot*q
        b=prior.copy();b[0]=math.log(max(.3,w@yt/w.sum()))
        for it in range(25):
            mu=np.exp(np.clip(x@b,-4,3))
            step=np.linalg.solve((x.T*(w*mu))@x+np.diag(pen+1e-6),x.T@(w*(mu-yt))+pen*(b-prior))
            b-=step
            if np.abs(step).max()<1e-6:break
        else:raise ValueError('Ajuste sin convergencia')
        attack=lambda t:b[2+idx[t]] if t in idx else -.1
        defense=lambda t:b[2+k+idx[t]] if t in idx else .1
        samples.append([[b[0]+b[1]+attack(h)+defense(v),b[0]+attack(v)+defense(h)] for h,v in targets])
    return np.exp(np.transpose(samples,(1,0,2)))

def refit(ms,games,hyb,rows):
    z=Modelo(ms,2026)
    grouped=defaultdict(list)
    for i,m in enumerate(games):
        grouped[m.league,dt.date.fromisoformat(min(m.day,FREEZE)).toordinal(),m.week].append(i)
    pred=np.empty((len(games),len(GRID),2))
    w=np.array([t[3] for t in GRID])[None,:,None]
    anchor=np.maximum(.05,np.array([h['estimacion'] for h in hyb])[:,:,0])
    for j,((lg,cut,week),ids) in enumerate(grouped.items()):
        r=solve(z,lg,cut,week,[games[i].clubs for i in ids])
        pred[ids]=np.repeat(r,4,axis=1)**w*anchor[ids,None,:]**(1-w)
        if j%100==0:print('Cortes recalculados',j,'/',len(grouped),flush=True)
    difference=np.max(np.abs(pred[:,START]-np.array([v['estimacion'] for v in rows])[:,:,0]))
    print('Diferencia máxima de reproducción',difference)
    assert difference<1e-8 and np.isfinite(pred).all()
    return pred
def losses(pred,y):
    # Log loss exacto, sin truncar la cola. Las tres modas se buscan en un soporte amplio.
    yy=y[:,None,:]
    log=(pred-yy*np.log(pred)+np.vectorize(math.lgamma)(1+yy)).sum(2)
    assert 1e-6<pred.min() and pred.max()<8
    g=np.arange(14)
    lp=g*np.log(pred[...,None])-np.vectorize(math.lgamma)(1+g)
    hit=[]
    for chunk,t in zip(lp,yy):
        score=(chunk[:,0,:,None]+chunk[:,1,None,:]).reshape(len(GRID),-1)
        top=np.argpartition(-score,2,axis=1)[:,:3]
        hit.append((top==t[0,0]*14+t[0,1]).any(1))
    return log,np.array(hit)

def calibrate(pred,y,v,mask):
    # Mínimo log loss del marcador. Desempate exacto por top 3. Sin consultar el mes evaluado.
    if mask.sum()<150:return START,np.ones(10)
    log,hit=losses(pred[mask],y[mask,:,0])
    ix=min(range(len(GRID)),key=lambda j:(log[:,j].mean(),-hit[:,j].mean()))
    # Corrección robusta del sesgo por mercado. El límite evita amplificar frecuencias raras.
    mult=np.linspace(.9,1.1,21)
    err=np.abs(v[mask,:,:,None]*mult-y[mask,:,:,None]).mean((0,1))
    ratio=mult[(err+.05*np.abs(mult-1)).argmin(1)]
    ratio[[0,6,9]]=1 # goles por el núcleo, rojas sin corrección y paradas por identidad
    return ix,ratio
def train():
    ms,games,n,vs,rows,hyb=data()
    pred=refit(ms,games,hyb,rows)
    actual=np.array([m.panel['real'] for m in games[:n]],float)
    assert actual.shape==(1320,2,10) and np.isfinite(actual).all() and (actual>=0).all()
    assert np.array_equal(actual[:,:,0],[m.score for m in games[:n]])
    v=np.array([p['estimacion'] for p in rows])
    dates=np.array([m.day for m in games[:n]])
    months=np.array([d[:7] for d in dates])
    new=np.empty_like(v)
    choices=[]
    for month in [*sorted(set(months)),'siguiente']:
        cutoff=month+'-01' if month!='siguiente' else FREEZE
        ix=np.where(months==month)[0] if month!='siguiente' else np.arange(n,len(games))
        prior=dates<cutoff
        j,mult=calibrate(pred[:n],actual,v[:n],prior)
        choices.append(dict(mes=month,corte=cutoff,ultimo=max(dates[prior]) if prior.any() else None,
                            anteriores=int(prior.sum()),n=len(ix),parametros=GRID[j],factores=mult))
        if month=='2026-12':
            log,hit=losses(pred[:n][prior],actual[prior,:,0])
            table('rejilla.csv',[dict(semivida=t[0],ridge=t[1],peso_tiros=t[2],peso_nucleo=t[3],
                n=log.shape[0],log_loss=log[:,i].mean(),top3=int(hit[:,i].sum()),elegida=int(i==j)) for i,t in enumerate(GRID)])
        new[ix]=v[ix]*mult
        new[ix,:,0]=pred[ix,j]
    new=np.array([reconcile(p) for p in new])
    output={}
    for i,m in enumerate(games):
        entry=nv.output(new[i,:,0])
        entry.update(estimacion=new[i].tolist(),corte=rows[i]['corte'],hasta=rows[i]['hasta'],fecha=m.day,liga=m.league,jornada=m.week)
        output[m.panel['key']]=entry
    dump('modelo.json',dict(version='V2 mensual experimental',corte_exclusivo=FREEZE,rejilla=len(GRID),seleccion=choices,
           fuentes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (nv.SNAP,P9/'panel.json',P9/'comparacion.json',HERE.parent/'goles_zip.py')}))
    dump('retrospectivo.json',{m.panel['key']:output[m.panel['key']] for m in games[:n]})
    dump('programados.json',{m.panel['key']:output[m.panel['key']] for m in games[n:]})
    print('Selección',[(r['mes'],r['anteriores'],r['parametros']) for r in choices])
    print('Finalizados',n,'programados',len(games)-n)
if __name__=='__main__':train()
