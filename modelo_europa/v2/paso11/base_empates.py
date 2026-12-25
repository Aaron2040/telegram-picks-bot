"""Prueba prepartido en la copia 2026/27. El panel de Telegram no se importa ni se escribe."""
from pathlib import Path
import sys,math
import numpy as np
import europa as ue
from collections import defaultdict,Counter
from datetime import date
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'paso10'))
from entrenar_v2 import data,FREEZE,nv
# Nombres de ESPN enlazados explícitamente a la etiqueta de la liga nacional.
NATIONAL={'Barcelona':'FC Barcelona','Manchester City':'Man City','Atlético Madrid':'Atlético de Madrid',
 'Manchester United':'Man Utd','AS Roma':'Roma','Bayern Munich':'FC Bayern München','Fenerbahce':'Fenerbahçe',
 'Villarreal':'Villarreal CF','Lille':'LOSC Lille','Lens':'RC Lens','PSV Eindhoven':'PSV','Feyenoord Rotterdam':'Feyenoord',
 'Bayer Leverkusen':'Bayer 04 Leverkusen','Benfica':'SL Benfica','AFC Bournemouth':'Bournemouth','NEC Nijmegen':'N.E.C. Nijmegen',
 'AZ Alkmaar':'AZ','AC Milan':'Milan','Stade Rennais':'Stade Rennais FC','Lyon':'Olympique Lyonnais','Marseille':'Olympique de Marseille',
 'Celta Vigo':'Celta','Brighton & Hove Albion':'Brighton','Braga':'SC Braga','Ajax Amsterdam':'Ajax','Getafe':'Getafe CF'}
def national(name):return NATIONAL.get(name,name)
def league_history(ms):
    d=defaultdict(list)
    for m in ms:
        if not m.panel or m.score is None:continue
        for side,attr in enumerate(('local','visita')):
            d[m.panel[attr]].append((m.day,m.week,np.array(m.panel['real'])[::1-2*side]))
    return {k:sorted(v,key=lambda x:x[:2]) for k,v in d.items()}
def features(m,v,h,hist,uehist):
    mh,ma=np.asarray(v['estimacion'])[:,0]
    ph,px,pa=v['probabilidad']
    # Previas desde la jornada 1. La parte europea usa solo fechas anteriores.
    sides=[];keyday=min(m.day,FREEZE)
    for side in ('local','visita'):
        team=m.panel[side]
        prev=[z for z in hist.get(team,[]) if z[0]<keyday and z[1]<m.week][-10:]
        eu=[r for r in uehist.get(team,[]) if r[0]<keyday]
        y=np.array([r[2] for r in prev])
        a=np.zeros(7)
        if len(y):
            a=np.array([np.mean(y[:,0,0]==y[:,1,0])-.24,(y[:,:,0].sum(1).mean()-3)/2,
                (y[:,0,0]-y[:,1,0]).mean()/2,(y[:,:,2].sum(1).mean()-9)/4,
                (y[:,0,2]-y[:,1,2]).mean()/5,(y[:,:,1].sum(1).mean()-27)/10,
                np.mean(y[:,0,0]==0)-.25])*len(y)/(len(y)+4)
        gap=100 if not eu else (date.fromisoformat(keyday)-date.fromisoformat(eu[-1][0])).days
        eu_x=[int(gap<=4),int(gap<=7),len(eu)/6,sum((x==b)-.24 for _,x,b in eu)/(len(eu)+4),sum(x-b for _,x,b in eu)/(len(eu)+4)]
        sides.append((a,np.array(eu_x)))
    (a,e),(b,f)=sides
    return np.r_[(mh+ma-3)/1.2,abs(mh-ma),mh-ma,abs(ph-pa),ph-pa,px-.24,
        (h['probabilidad'][1]-px)*10,abs(mh-ma)<.35,a+b,abs(a-b),e+f,abs(e-f)]
def fitdraw(x,y,p,reg):
    # Regresión binomial penalizada. El offset es el logit original de la V2.
    mean=x.mean(0);std=np.maximum(x.std(0),.15)
    z=np.column_stack([np.ones(len(x)),np.clip((x-mean)/std,-3,3)])
    offset=np.log(p/(1-p));b=np.zeros(z.shape[1])
    penalty=np.r_[reg*.2,np.full(z.shape[1]-1,reg)]
    for _ in range(20):
        r=1/(1+np.exp(-(offset+z@b)))
        u=np.linalg.solve((z.T*(r*(1-r)))@z+np.diag(penalty),z.T@(r-y)+penalty*b)
        b-=u
        if abs(u).max()<1e-9:break
    return mean,std,b
def draw_apply(x,p,fit):
    mean,std,b=fit
    delta=b[0]+np.clip((x-mean)/std,-3,3)@b[1:]
    out=p.copy()
    out[:,1]*=np.exp(np.clip(delta,-1.4,1.4))
    return out/out.sum(1,keepdims=True)
def policy(probs,factor):
    return (probs*np.array([1.,factor,1.])).argmax(1)
def grade(y,p,decision):
    return dict(hits=int((decision==y).sum()),ll=float(-np.log(p[np.arange(len(p)),y]).mean()),
        brierX=float(((p[:,1]-(y==1))**2).mean()),x_true=int((y==1).sum()),x_pick=int((decision==1).sum()),
        x_hit=int(((decision==1)&(y==1)).sum()),recall=[float(np.mean(decision[y==k]==k)) if (y==k).any() else None for k in range(3)],
        matriz=[[int(((decision==j)&(y==i)).sum()) for j in range(3)] for i in range(3)])
def groups():
    i,j=np.indices((24,24))
    return np.select([(i==0)&(j==0),(i==1)&(j==1),i==j,(i==1)&(j==0),(i==0)&(j==1),(i==2)&(j==1),(i==1)&(j==2),i>j],range(8),default=8).ravel()
def mass(mu):
    z=np.arange(24);lp=z*np.log(mu[:,:,None])-mu[:,:,None]-np.array([math.lgamma(t+1) for t in z])
    mat=np.exp(lp[:,0,:,None]+lp[:,1,None,:]).reshape(len(mu),-1)
    assert np.max(abs(mat.sum(1)-1))<1e-9
    return mat
def correct(mat,code,ids,prior):
    # Penalización hacia la distribución publicada con masa de prior constante.
    bins=groups();ev=np.bincount(bins,weights=mat[ids].sum(0))
    obs=np.bincount(bins[code[ids]],minlength=9)
    return (obs+prior*ev/len(ids))/(ev+prior*ev/len(ids))
def run():
    ms,g,n,p,rows,h=data()
    mh=league_history(ms)
    euro=ue.read(ue.OUT/'europa.json')
    uehist=defaultdict(list)
    for comp in euro.values():
        for r in comp['partidos']:
            if r['goles'] is None:continue
            for side,t in enumerate(r['equipos']):
                uehist[national(t)].append((r['fecha'],r['goles'][side],r['goles'][1-side]))
    for t in uehist:uehist[t].sort()
    x=np.array([features(m,v,r,mh,uehist) for m,v,r in zip(g,rows,h)])
    assert x.shape==(len(g),32) and np.isfinite(x).all()
    score=np.array([m.score for m in g[:n]])
    code=score[:,0]*24+score[:,1]
    truth=(np.sign(score[:,1]-score[:,0])+1).astype(int)
    probs=np.array([v['probabilidad'] for v in rows])
    mu=np.array([v['estimacion'] for v in rows])[:,:,0]
    mat=mass(mu)
    top=np.argsort(-mat,axis=1,kind='stable')[:,:3]
    assert np.array_equal(top,[[t['local']*24+t['visita'] for t in v['marcadores'][:3]] for v in rows])
    months=np.array([m.day[:7] if m.score is not None else 'futuro' for m in g])
    # Elegir complejidad por pérdida anterior. No se eligen los factores por los aciertos de diciembre.
    options=[(k,b) for k in [8,22,32] for b in (60,240,900)]
    preds={opt:probs.copy() for opt in options}
    calibrated=probs.copy()
    fixed=top.copy();free=top.copy()
    chosen=[];groupscore=groups()
    for month in sorted(set(months)):
        idx=np.where(months==month)[0]
        train=np.where(months[:n]<month)[0]
        if len(train)<150:continue
        fits={}
        for k,reg in options:
            param=fitdraw(x[train,:k],(truth[train]==1).astype(float),probs[train,1],reg)
            preds[k,reg][idx]=draw_apply(x[idx,:k],probs[idx],param)
            fits[k,reg]=param
        option=(32,240) if len(train)<400 else min(options,key=lambda t:-np.log(preds[t][train,truth[train]]).mean())
        calibrated[idx]=preds[option][idx]
        # Clasificación de marcadores independiente de la decisión 1X2.
        scale=correct(mat,code,train,400)
        rank=mat[idx]*scale[groupscore]
        order=np.argsort(-np.take_along_axis(rank,top[idx],axis=1),axis=1,kind='stable')
        fixed[idx]=np.take_along_axis(top[idx],order,axis=1)
        free[idx]=np.argsort(-rank,axis=1,kind='stable')[:,:3]
        chosen.append(dict(mes=month,previos=len(train),opcion=option,escala=scale,coeficientes=list(fits[option])))

    decisions={'V2':probs.argmax(1),'Probabilidad':calibrated.argmax(1)}
    # Alternativas de decisión. El peso no modifica las probabilidades declaradas.
    for fact in (1.15,1.25,1.35,1.45):
        decisions['X'+str(fact)]=policy(calibrated,fact)
    adaptive=calibrated.argmax(1)
    for one in chosen:
        month=one['mes']
        prev=np.where(months[:n]<month)[0]
        def objective(f):
            opt=policy(calibrated[prev],f)
            obs=truth[prev]
            balanced=np.mean([np.mean(opt[obs==k]==k) for k in range(3)])
            return .5*(opt==obs).mean()+.5*balanced
        w=max([1.10,1.15,1.2,1.25,1.3,1.35,1.4,1.45],key=objective) if len(prev)>=400 else 1.25
        one['preferencia']=w
        idx=np.where(months==month)[0];adaptive[idx]=policy(calibrated[idx],w)
    decisions['Adaptativa']=adaptive
    decisions['X1.25 base']=policy(probs,1.25)
    assert np.array_equal(np.sort(fixed,1),np.sort(top,1))
    dates=np.array([m.day for m in g[:n]])
    def summary(ix,bootstrap=False):
        y=truth[ix];actual=code[ix]
        stats={k:grade(y,(probs if k in ('V2','X1.25 base') else calibrated)[ix],q[ix]) for k,q in decisions.items()}
        for k,q in preds.items():
            stats[str(k)]=grade(y,q[ix],policy(q[ix],1.25))
        scores={k:dict(top1=int((a[ix,0]==actual).sum()),top3=int((a[ix]==actual[:,None]).any(1).sum()),
                 unos=int((a[ix,0]==25).sum())) for k,a in [('V2',top),('Protegida',fixed),('Libre',free)]}
        if bootstrap:
            unique,days=np.unique(dates[ix],return_inverse=True)
            w=np.random.default_rng(1234).multinomial(len(unique),np.full(len(unique),1/len(unique)),size=4000)[:,days].astype(float)
            w/=w.sum(1,keepdims=True)
            for k,q in decisions.items():
                effect=1.*(q[ix]==y)-(decisions['V2'][ix]==y)
                stats[k]['ic']=np.quantile(w@effect,[.025,.975])
        return dict(n=len(ix),signo=stats,marcadores=scores)
    league=np.array([m.league for m in g[:n]])
    splits={'J2+':np.arange(n),'antes de diciembre':np.where(months[:n]<'2026-12')[0]}
    splits.update({m:np.where(months[:n]==m)[0] for m in sorted(set(months[:n]))})
    splits.update({m:np.where(league==m)[0] for m in sorted(set(league))})
    results={k:summary(ix,k in ('J2+','2026-12')) for k,ix in splits.items()}
    for k in ('J2+','2026-12'):
        a=results[k]
        print(k,a['marcadores'])
        for key,r in a['signo'].items():
            if '(' not in key:print(key,r['hits'],r['x_pick'],r['x_hit'],round(r['ll'],5),round(r['brierX'],5))
    print('Selecciones',[(t['mes'],t['opcion'],t['preferencia']) for t in chosen])
    def fmt(z):return [[int(t//24),int(t%24)] for t in z]
    ue.dump('entrenamiento.json',dict(cortes=chosen,comparacion=results))
    ue.dump('liga_predicciones.json',[dict(id=m.panel['key'],liga=m.league,fecha=m.day,jornada=m.week,hasta=v['hasta'],
       p_base=probs[i],p_calibrada=calibrated[i],signos={k:int(t[i]) for k,t in decisions.items()},
       top_original=fmt(top[i]),top_protegido=fmt(fixed[i]),top_libre=fmt(free[i]),final=m.score) for i,(m,v) in enumerate(zip(g,rows))])
    ue.csvout('ligas.csv',[dict(grupo=tag,n=s['n'],variante=t,aciertos=q['hits'],x_reales=q['x_true'],x_elegidas=q['x_pick'],x_correctas=q['x_hit'],logloss=q['ll'],brier_x=q['brierX']) for tag,s in results.items() for t,q in s['signo'].items()])
if __name__=='__main__':run()
