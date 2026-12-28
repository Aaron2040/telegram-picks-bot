"""Métricas e intervalos emparejados por fecha completa."""
from collections import defaultdict
from functools import lru_cache
import numpy as np
from .previas import check

REPS=10000
SEED=2627
MINIMUM=300

@lru_cache(maxsize=12)
def draws(n,reps=REPS):
    return np.random.default_rng(SEED).integers(n,size=(reps,n),dtype=np.int64)

def divide(a,b):
    return np.divide(a,b,out=np.full_like(b,np.nan,dtype=float),where=b>0)

def limits(vals,ndays,adjust=False):
    good=vals[np.isfinite(vals)]
    if ndays<2 or not len(good):return [None,None]
    return list(map(float,np.quantile(good,[.0125,.9875] if adjust else [.025,.975])))

def interval(result,name,value,sims,days):
    result[name]=value
    lo,hi=limits(sims,days)
    result[name+'_inf95']=lo
    result[name+'_sup95']=hi

def trajectory(profits):
    total=peak=drop=streak=longest=prefix=0
    for k,p in enumerate(profits):
        total+=p
        peak=max(peak,total)
        drop=max(drop,peak-total)
        streak=streak+1 if p<0 else 0
        longest=max(longest,streak)
        if prefix==k and p<0:prefix+=1
    return total,peak,drop,longest,prefix,streak

def paths(profits,idx):
    blocks=np.asarray([(*trajectory(p),min(np.cumsum([0]+p)),len(p)) for p in profits])
    totals,peaks,drops,lengths,starts,ends,lows,size=blocks.T
    level,peak,drop,streak,longest=np.zeros((5,len(idx)))
    # Al recorrer los bloques solo se arrastran nivel, máximo y racha final.
    for col in idx.T:
        drop=np.maximum(np.maximum(drop,drops[col]),peak-level-lows[col])
        peak=np.maximum(peak,level+peaks[col])
        level+=totals[col]
        longest=np.maximum(longest,np.maximum(lengths[col],streak+starts[col]))
        streak=np.where(ends[col]==size[col],streak+ends[col],ends[col])
    return drop,longest

def matrix(days,items):
    group=defaultdict(list)
    for key,hit,odd,clv in sorted(items):
        group[key[0]].append((hit,odd,clv))
    daily=[];seq=[]
    for day in days:
        bets=group[day]
        closes=[b[2] for b in bets if b[2] is not None]
        profit=[o-1 if hit else -1. for hit,o,_ in bets]
        seq.append(profit)
        daily.append((len(bets),sum(h for h,_,_ in bets),sum(o for _,o,_ in bets),
                      sum(profit),len(closes),sum(closes)))
    a=np.array(daily,float).reshape(-1,6)
    check(a[:,0].sum()==len(items),'Fecha ajena al universo')
    return a,seq

def metrics(days,items,reps=REPS):
    a,seq=matrix(days,items)
    total,hits,price_sum,pnl,nclv,clv_sum=a.sum(0)
    d=int(np.count_nonzero(a[:,0]))
    dc=int(np.count_nonzero(a[:,4]))
    result=dict(fechas=len(days),fechas_liquidadas=d,liquidadas=int(total),
                aciertos=int(hits),con_clv=int(nclv),sin_clv=int(total-nclv),fechas_clv=dc)
    idx=draws(len(days),reps) if total else None
    if total:
        n,h,o,g,c,v=np.stack([x[idx].sum(1) for x in a.T])
        drop,streak=paths(seq,idx)
        _,_,maxdrop,maxrun,_,_=trajectory([p for ps in seq for p in ps])
    else:
        n=h=o=g=c=v=drop=streak=np.zeros(reps)
        maxdrop=maxrun=None
    result.update(replicas_sin_liquidaciones=int((n==0).sum()),replicas_sin_clv=int((c==0).sum()))
    interval(result,'acierto_pct',float(100*hits/total) if total else None,100*divide(h,n),d)
    interval(result,'cuota',float(price_sum/total) if total else None,divide(o,n),d)
    interval(result,'saldo_u',float(pnl),np.where(n,g,np.nan),d)
    roi=100*divide(g,n)
    interval(result,'roi_pct',float(100*pnl/total) if total else None,roi,d)
    result['roi_inf975'],result['roi_sup975']=limits(roi,d,True)
    interval(result,'clv_pct',float(100*clv_sum/nclv) if nclv else None,100*divide(v,c),dc)
    interval(result,'caida_u',maxdrop,np.where(n,drop,np.nan),d)
    interval(result,'racha_perdidas',maxrun,np.where(n,streak,np.nan),d)
    result['coste_racha_u']=maxrun
    return result

def calibration(days,cells,reps=REPS):
    # Calcular todos los intervalos por fecha con los mismos sorteos.
    if not cells:return []
    idx=draws(len(days),reps)
    weights=np.zeros(idx.shape,dtype=float)
    for col in idx.T:
        weights[np.arange(reps),col]+=1
    dayid={d:i for i,d in enumerate(days)}
    rows=[]
    for (market,sign,band),obs in sorted(cells.items()):
        a=np.zeros((len(days),3))
        for day,p,win in obs:a[dayid[day]]+=[1,p,win]
        n,s,h=a.sum(0)
        nd=int((a[:,0]>0).sum())
        r=dict(mercado=market,signo=sign,tramo=band,n=int(n),fechas=nd)
        size,pred,actual=(weights@a).T
        r['replicas_sin_dato']=int((size==0).sum())
        interval(r,'p_pct',float(100*s/n),100*divide(pred,size),nd)
        interval(r,'frecuencia_pct',float(100*h/n),100*divide(actual,size),nd)
        interval(r,'brecha_pp',float(100*(h-s)/n),100*divide(actual-pred,size),nd)
        rows.append(r)
    return rows

def select(rows):
    chosen={}
    for rule in ('R1','R2'):
        ok=[r for r in rows if r['regla']==rule and r['temporada']=='2024/25' and r['liga']=='TOTAL'
            and r['metodo']=='avg_prop' and r['universo']=='propio' and r['liquidadas']>=MINIMUM]
        best=max(ok,key=lambda r:(r['roi_pct'],r['liquidadas'],-r['umbral_pct'],r['mercado']=='1X2'),default=None)
        chosen[rule]=[best['mercado'],best['umbral_pct']] if best else None
    return chosen

def passes(row):
    return (row['temporada']=='2025/26' and row['liga']=='TOTAL' and row['regla'] in ('R1','R2')
            and row['metodo']=='avg_prop' and row['universo']=='propio'
            and row['liquidadas']>=MINIMUM and row['fechas_liquidadas']>=2 and row['fechas_clv']>=2
            and row['roi_inf975'] is not None and row['roi_inf975']>0
            and row['clv_pct'] is not None and row['clv_pct']>0)
