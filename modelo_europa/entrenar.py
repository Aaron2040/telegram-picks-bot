"""Modelo prepartido para la última jornada de cada una de cinco ligas.
Procesa localmente los CSV de preparar.py. Solo requiere numpy.
"""
import csv,json,math,itertools
from collections import defaultdict
from datetime import date
import numpy as np
if __package__:
    from .preparar import MET,ESTILO,LIGAS,PLAYER,OUT,table
else:
    from preparar import MET,ESTILO,LIGAS,PLAYER,OUT,table

N=10000
CUT='2018-05-12'
# Límites para informar el error dentro de una tolerancia. No son aciertos exactos.
TOL=np.array([1,4,2,2,4,1,0])
def read(file):
    with (OUT/file).open(encoding='utf-8-sig') as f: return list(csv.DictReader(f,delimiter=';'))
def last(r):
    return int(r['jornada'])==(34 if r['liga']=='Bundesliga' else 38)
def pairrows(rows):
    games=[rows[i:i+2] for i in range(0,len(rows),2)]
    assert all(a['id']==b['id'] and (a['local'],b['local'])==('1','0') for a,b in games)
    return games
def vec(r): return np.array([float(r[m]) for m in MET+ESTILO])
def style(v):
    return np.r_[v[:7],v[7],v[8]/max(v[7],1),v[9:12]/max(v[7],1),v[12:]]
def profile(history,when,home):
    a=np.array([z[1] for z in history])
    basic=a.mean(0)
    recent=a[-5:].mean(0)
    split=[z[1] for z in history if z[2]==home]
    venue=(np.sum(split,axis=0)+4*basic)/(len(split)+4)
    coach=history[-1][3]
    same=[]
    for z in reversed(history):
        if z[3]!=coach:break
        same.append(z[1])
    tactic=(np.sum(same,axis=0)+5*basic)/(len(same)+5)
    return (basic,recent,venue,tactic,min(14,(date.fromisoformat(when)-date.fromisoformat(history[-1][0])).days),min(len(same),12))
def features(pa,pb,league,home):
    a,r,v,t,d,n=pa
    b,s,w,u,e,m=pb
    def perf(x):return np.r_[x[0,:7],x[1,:7]]
    def tactics(x):return np.r_[style(x[0])[7:],style(x[1])[7:]]
    def quality(x):
        diff=x[0]-x[1]
        return [diff[0],diff[1],diff[2],diff[3],diff[7],diff[-2]]
    fixed=[int(home),*[int(league==l) for l in LIGAS.values()]]
    small=np.r_[fixed,quality(a),quality(b),perf(a),perf(b)]
    mid=np.r_[small,tactics(a),tactics(b),d,e]
    full=np.r_[mid,perf(r),perf(s),perf(v),perf(w),n,m,quality(t),quality(u),tactics(t),tactics(u)]
    return full,(len(fixed),len(small),len(mid),len(full))
def design(games):
    hist=defaultdict(list); items=[]; X=[]; y=[]; base=[]
    for when,group in itertools.groupby(games,key=lambda game:game[0]['fecha']):
        today=list(group)
        for a,b in today:
            ha,hb=hist[a['equipo']],hist[b['equipo']]
            if min(len(ha),len(hb))<5: continue
            if last(a):
                assert len(ha)==len(hb)==int(a['jornada'])-1
            pa,pb=profile(ha,when,True),profile(hb,when,False)
            x,dims=features(pa,pb,a['liga'],True)
            z,_=features(pb,pa,a['liga'],False)
            X.append([x,z]);items.append([a,b])
            base.append([pa[0][0,:7],pb[0][0,:7]])
            y.append([vec(a)[:7],vec(b)[:7]])
        for a,b in today:
            if last(a): continue
            for one,other in ((a,b),(b,a)):
                hist[one['equipo']].append((when,np.array([vec(one),vec(other)]),one['local']=='1',one['tecnico']))
    return items,np.array(X),np.array(y),np.array(base),dims

def fit(x,y,width,pen):
    # Poisson log-lineal regularizado. Se ajustan media y escala solo dentro del corte.
    x=x.reshape(-1,x.shape[-1])[:,:width]
    y=y.reshape(-1,y.shape[-1])
    center=x.mean(0);scale=np.maximum(x.std(0),1e-5)
    z=np.column_stack((np.ones(len(x)),np.clip((x-center)/scale,-4,4)))
    co=np.zeros((width+1,y.shape[1]))
    # Normalizar la penalización por el conteo medio.
    for j in range(y.shape[1]):
        obs=y[:,j];b=co[:,j];b[0]=np.log(max(.001,obs.mean()))
        reg=np.eye(width+1)*pen*len(z)*max(.01,obs.mean())
        reg[0,0]=0
        for _ in range(12):
            mu=np.exp(np.clip(z@b,-8,6))
            step=np.linalg.solve(z.T@(z*mu[:,None])+reg,z.T@(mu-obs)+reg@b)
            b-=step
            if np.linalg.norm(step)<1e-7: break
    return {'centro':center,'escala':scale,'coef':co}
def apply(model,x):
    center=model['centro']; scale=model['escala'];b=model['coef']
    z=np.clip((x[...,:len(center)]-center)/scale,-4,4)
    return np.exp(np.clip(z@b[1:]+b[0],-8,6))
def consistent(p):
    p=p.copy()
    p[...,2]=np.minimum(p[...,1],p[...,2])
    p[...,0]=np.minimum(p[...,0],p[...,2])
    return p
def optimize(items,X,y,dims):
    dates=np.array([a['fecha'] for a,b in items])
    start=['2018-01-01','2018-02-01','2018-03-01','2018-04-01',CUT]
    grid=[(width,pen) for width in dims for pen in (.05,.3,1.,3.,10.)]
    folds=[]
    for before,after in zip(start,start[1:]):
        tr=dates<before; va=(dates>=before)&(dates<after)
        assert not any(last(items[k][0]) for k in np.where(tr|va)[0])
        print('Validación',before,'a',after,len(y[tr]),len(y[va]),flush=True)
        ps=np.stack([apply(fit(X[tr],y[tr],*config),X[va]) for config in grid])
        folds.append((ps,y[va]))
    pp=np.concatenate([f[0] for f in folds],axis=1)
    vv=np.concatenate([f[1] for f in folds],axis=0)
    losses=np.mean(pp-vv*np.log(pp),axis=(1,2))
    # Combinación convexa de tres candidatos de mejor validación por salida.
    chosen=np.argsort(losses,axis=0)[:3]
    weights=np.zeros_like(losses)
    for k in range(len(MET)): weights[chosen[:,k],k]=1/3
    cfg=[(w,p,t) for (w,p),t in zip(grid,weights) if t.sum()>0]
    print('Selección',[(MET[j],[grid[i] for i in chosen[:,j]]) for j in range(len(MET))])
    return cfg,len(vv)

def train(items,X,y,config):
    forecasts={}; models={}; dates=np.array([a['fecha'] for a,b in items])
    final=np.array([last(a) for a,b in items])
    assert final.sum()==49
    for when in [CUT,'2018-05-19']:
        test=final & ((dates<'2018-05-19') if when==CUT else (dates>='2018-05-19'))
        tr=(dates<when)&~final
        assert max(dates[tr])<min(dates[test])
        mixed=np.zeros_like(y[test]); parts=[]
        for w,p,weight in config:
            fitted=fit(X[tr],y[tr],w,p)
            mixed+=apply(fitted,X[test])*weight
            parts.append(dict(ancho=w,lambda_ridge=p,pesos=weight,**fitted))
        models[when]=dict(entrenados=int(tr.sum()),ultima_fecha=str(max(dates[tr])),componentes=parts)
        for k,vals in zip(np.where(test)[0],consistent(mixed)):
            forecasts[int(k)]=(vals,when)
    return forecasts,models
PACE=40
DOM_SD=.165
def simulate(pred,seed,N=N,*,goals_only=False):
    # Remates = goles + al arco sin gol + restantes. Choques compartidos por ritmo y arbitraje.
    rng=np.random.default_rng(seed)
    pace=rng.gamma(PACE,1/PACE,(N,1))
    dominance=rng.normal(0,DOM_SD,(N,1))
    attack=pace*np.exp(dominance*np.array([1.,-1.])-DOM_SD**2/2)
    contact=rng.gamma(40,1/40,(N,1))
    severity=rng.gamma(10,.1,(N,1))
    goals=rng.poisson(pred[:,0]*attack)
    if goals_only:
        return goals[:,:,None]
    v=np.zeros((N,2,pred.shape[1]),dtype=np.int32)
    v[:,:,0]=goals
    v[:,:,2]=v[:,:,0]+rng.poisson(np.maximum(0,pred[:,2]-pred[:,0])*attack)
    v[:,:,1]=v[:,:,2]+rng.poisson(np.maximum(0,pred[:,1]-pred[:,2])*attack)
    v[:,:,3]=rng.poisson(pred[:,3]*attack)
    v[:,:,4]=rng.poisson(pred[:,4]*contact)
    v[:,:,5]=rng.poisson(pred[:,5]*contact*severity)
    v[:,:,6]=rng.poisson(pred[:,6]*severity)
    if pred.shape[1]==10:
        v[:,:,7]=rng.poisson(pred[:,7]*attack)
        frac=np.clip(pred[:,8]/np.maximum(pred[:,1]-pred[:,2],.001),0,1)
        v[:,:,8]=rng.binomial(v[:,:,1]-v[:,:,2],frac)
        v[:,:,9]=v[:,::-1,2]-v[:,::-1,0]
    return v
def lineup_labels(mixture,seed,n):
    w=np.array([part['peso'] for part in mixture],float)
    if not len(w) or np.any(w<0) or not np.isclose(w.sum(),1):
        raise ValueError('Mezcla de alineaciones incorrecta')
    return np.random.default_rng(seed).choice(len(w),size=n,p=w/w.sum())

def simulate_style(mixture,seed,n,*,goals_only=False):
    """Intercalar escenarios de ambos onces, manteniendo la misma semilla en las repeticiones."""
    labels=lineup_labels(mixture,seed,n)
    out=np.empty((n,2,1 if goals_only else 10),np.int32)
    for i,part in enumerate(mixture):
        mask=labels==i
        if mask.any():
            out[mask]=simulate(np.asarray(part['tasas']),seed+65537*(i+1),int(mask.sum()),goals_only=goals_only)
    return out

def result(g):
    return np.where(g[...,0]>g[...,1],0,np.where(g[...,0]==g[...,1],1,2))
def label(x):return ['1','X','2'][int(x)]
def jsonwrite(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,default=lambda x:x.tolist(),allow_nan=False),encoding='utf8')
def player_model(items,forecasts):
    appearances=defaultdict(dict); names={}
    for r in read('jugadores.csv'):
        pid=r['jugador'];names[pid]=r['persona']
        appearances[r['id'],r['equipo']][pid]=np.array([float(r[f]) for f in ['titular','min_aprox']+PLAYER])
    allgames=pairrows(read('equipos.csv'))
    hist=defaultdict(list);trainx=[];trainy=[];requests={}
    final={items[k][0]['id']:(pred,when) for k,(pred,when) in forecasts.items()}
    for a,b in allgames:
        for side,r in enumerate((a,b)):
            team=r['equipo'];past=hist[team];now=appearances[r['id'],team]
            if len(past)>=5 and (last(r) or r['fecha']<CUT):
                pool=sorted(set().union(*(list(g) for g in past[-5:])))
                xx=[];yy=[]
                for pid in pool:
                    arr=np.array([g.get(pid,np.zeros(8)) for g in past])
                    recent=arr[-5:]
                    rates=(arr[:,2:].sum(0)+np.array([2,.6,2,.3,1,.7]))/(arr[:,1].sum()/90+2)
                    xx.append(np.r_[arr.mean(0),recent.mean(0),arr[-1,:2],rates,float(r['local'])])
                    yy.append(now.get(pid,np.zeros(8))[2:])
                if last(r): requests[r['id'],team]=(r,side,pool,np.array(xx),np.array(yy))
                else:trainx.extend(xx);trainy.extend(yy)
            if not last(r):past.append(now)
    model=fit(np.array(trainx),np.array(trainy),len(trainx[0]),.6)
    out=[]
    for (mid,team),(r,side,pool,x,y) in requests.items():
        pr=apply(model,x)
        # Distribuir por cuotas históricas del grupo probable. No se usa el once real.
        for j,teamidx in enumerate([1,2,4,5]):
            pr[:,j]*=final[mid][0][side,teamidx]/max(.001,pr[:,j].sum())
        pr[:,1]=np.minimum(pr[:,0],pr[:,1])
        for pid,est,obs in zip(pool,pr,y):
            row=dict(id=mid,liga=r['liga'],equipo=r['nombre'],jugador=names[pid],id_jugador=pid)
            for k,f in enumerate(PLAYER):
                row[f+'_prev']=round(float(est[k]),3);row[f+'_real']=int(obs[k])
            out.append(row)
    table('prueba_jugadores.csv',out)
    jsonwrite(OUT/'modelo_jugadores.json',model)
    return len(trainx),len(out)

def evaluate(items,forecasts,y,base):
    games=[];rows=[];simlist=[]
    for k,(p,when) in forecasts.items():
        a,b=items[k];v=simulate(p,int(a['id']))
        probs=np.bincount(result(v[:,:,0]),minlength=3)/N
        final_score=y[k].astype(int)
        interval=np.quantile(v.sum(axis=1),[.1,.9],axis=0,method='inverted_cdf')
        pick=int(probs.argmax()); actual=int(result(final_score[:,0]))
        rec=dict(id=a['id'],fecha=a['fecha'],liga=a['liga'],local=a['nombre'],visita=b['nombre'],
          corte=when,prev=label(pick),real=label(actual),p1=probs[0],pX=probs[1],p2=probs[2])
        for j,m in enumerate(MET):
            for side,flag in enumerate(['L','V']):
                rec[m+'_'+flag+'_prev']=round(p[side,j],3)
                rec[m+'_'+flag+'_real']=int(final_score[side,j])
            rec[m+'_total_prev']=round(p[:,j].sum(),3)
            rec[m+'_total_real']=int(final_score[:,j].sum())
            rec[m+'_p10']=int(interval[0,j]);rec[m+'_p90']=int(interval[1,j])
        rows.append(rec)
        games.append(dict(id=a['id'],local=a['nombre'],visita=b['nombre'],liga=a['liga'],fecha=a['fecha'],
           corte=when,estimacion=p,real=final_score,referencia=base[k],probabilidad=probs,
           intervalo=interval,resultado=label(actual),eleccion=label(pick)))
        simlist.append(v)
    table('prueba_49.csv',rows)
    pred=np.array([g['estimacion'] for g in games]);obs=np.array([g['real'] for g in games])
    ref=np.array([g['referencia'] for g in games])
    probs=np.array([g['probabilidad'] for g in games])
    exact=np.array([g['resultado']==g['eleccion'] for g in games])
    ix=result(obs[:,:,0])
    rounded=np.floor(pred+.5)
    summary=dict(n=len(rows),aciertos_1x2=int(exact.sum()),siempre_local=int((ix==0).sum()),
        marcador_exacto=int((rounded[:,:,0]==obs[:,:,0]).all(axis=1).sum()),
        brier=float(np.sum((probs-np.eye(3)[ix])**2,axis=1).mean()),
        log_loss=float(-np.log(probs[np.arange(len(ix)),ix].clip(.00001)).mean()),
        por_liga={},conteos=[])
    for league in LIGAS.values():
        ok=np.array([g['liga']==league for g in games])
        summary['por_liga'][league]=[int(exact[ok].sum()),int(ok.sum())]
    for j,m in enumerate(MET):
        totals=pred[:,:,j].sum(1);actual=obs[:,:,j].sum(1)
        lo,hi=np.array([g['intervalo'][:,j] for g in games]).T
        delta=abs(np.floor(totals+.5)-actual)
        summary['conteos'].append(dict(estadistica=m,mae_equipo=round(float(abs(pred[:,:,j]-obs[:,:,j]).mean()),3),
          mae_total=round(float(abs(totals-actual).mean()),3),mae_media_previa=round(float(abs(ref[:,:,j].sum(1)-actual).mean()),3),
          exactos=int((delta==0).sum()),tolerancia=int(TOL[j]),dentro=int((delta<=TOL[j]).sum()),
          intervalo80=int(((lo<=actual)&(actual<=hi)).sum())))
    table('metricas.csv',summary['conteos'])
    jsonwrite(OUT/'resultados.json',dict(resumen=summary,partidos=games))
    np.savez_compressed(OUT/'escenarios.npz',partidos=np.array([g['id'] for g in games]),simulaciones=np.array(simlist,dtype=np.int16))
    print(json.dumps(summary,ensure_ascii=False,indent=1))
def main():
    items,X,y,base,dims=design(pairrows(read('equipos.csv')))
    cfg,nval=optimize(items,X,y,dims)
    forecasts,models=train(items,X,y,cfg)
    jsonwrite(OUT/'modelos.json',dict(variables=MET,validacion=nval,cortes=models))
    np.savez_compressed(OUT/'entradas_prueba.npz',ids=[items[k][0]['id'] for k in forecasts],x=X[list(forecasts)])
    print('Jugadores, filas ajuste y prueba',player_model(items,forecasts))
    evaluate(items,forecasts,y,base)
if __name__=='__main__':main()
