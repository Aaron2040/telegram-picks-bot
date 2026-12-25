"""Ajuste por máxima verosimilitud de distribuciones conjuntas de goles.
Importa solo las copias de los laboratorios. Los sensores se construyen a fecha de corte.
"""
from pathlib import Path
import os,sys,json,math,csv,hashlib
from collections import defaultdict,Counter
from datetime import date
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
HERE=Path(__file__).resolve().parent
V=HERE.parent
ROOT=V.parents[1]
OUT=HERE/'resultados'
OUT.mkdir(exist_ok=True)
sys.path[:0]=[str(V/'paso11'),str(V/'paso10')]
from base_empates import data,FREEZE,nv,ue,national
from torneos import prior_europe
def dump(name,obj):
    (OUT/name).write_text(json.dumps(obj,default=lambda x:x.tolist(),ensure_ascii=False,allow_nan=False),encoding='utf8')
def export(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader();w.writerows(rows)
def read(name):return json.loads(Path(name).read_text(encoding='utf8'))
def day(x):return date.fromisoformat(x).toordinal()
SIZE=24
L,R=np.indices((SIZE,SIZE)).reshape(2,-1)
T=np.sign(R-L)+1
SIGN=(T[:,None]==np.arange(3)).astype(float)
MASS=(L==R).astype(float)
FACTOR=np.array([math.lgamma(i+1) for i in range(SIZE)])
def distribution(mu,hyb):
    if not hyb:
        a=mu[:,:,None]
        lp=np.arange(SIZE)*np.log(a)-a-FACTOR
        res=np.exp(lp[:,0,:,None]+lp[:,1,None,:]).reshape(len(mu),-1)
    else:
        # La mezcla Gamma-Normal conserva el ritmo y dominio de la base H.
        pace=nv.ev.a.PACE;sd=nv.ev.a.DOM_SD
        v,w=np.polynomial.hermite.hermgauss(16)
        c=np.array([math.lgamma(pace+q)-math.lgamma(pace)-q*math.log(pace) for q in range(2*SIZE)])
        off=c[L+R]-FACTOR[L]-FACTOR[R]
        res=np.zeros((len(mu),len(L)))
        for d,u in zip(v,w):
            rates=mu*np.exp(sd*math.sqrt(2.)*d*np.array([1.,-1.])-sd**2/2)
            res+=u/math.sqrt(math.pi)*np.exp(off+np.log(rates)@np.array([L,R])-np.log1p(rates.sum(1,keepdims=True)/pace)*(pace+L+R))
    assert np.max(abs(res.sum(1)-1))<1e-4
    return res/res.sum(1,keepdims=True)

def strength(hist,cut,league,week):
    # Historias por orden de disputa. Comparar las jornadas solo dentro de la misma liga.
    rating=defaultdict(float);recent=defaultdict(list)
    for dt,lg,j,clubs,goals,stats in hist:
        if dt>=cut:break
        if j and lg==league and j>=week:continue
        h,v=clubs
        win=1/(1+math.exp(-(rating[h]-rating[v]+.25)))
        inc=.17*(float(goals[0]>goals[1])+.5*float(goals[0]==goals[1])-win)
        rating[h]+=inc;rating[v]-=inc
        if day(cut)-day(dt)>330:continue
        for k,t in enumerate(clubs):
            a,b=goals[::1-2*k]
            if stats is not None:
                s,z=stats[::1-2*k]
                shots=(s[0]-z[0])/10
                target=(s[1]-z[1])/5
                pres=(s[2]-z[2])/5
                quality=(s[1]+z[1]-9)/4
            else:shots=target=pres=quality=np.nan
            recent[t].append([day(cut)-day(dt),a,b,inc*(1-2*k)*10,shots,target,pres,quality])
    return rating,recent
def history_vector(pair,context):
    rating,history=context
    def single(team):
        if not history[team]:return np.zeros(10)
        rows=np.array(history[team][-10:],float)
        gap=rows[-1,0]
        a,b=rows[:,1],rows[:,2]
        w=2.**(-np.arange(len(a))[::-1]/6)
        basic=w@np.stack([a-1.5,b-1.5,rows[:,3],(a==b)-.25,(a==0)-.25],axis=1)/(w.sum()+4)
        indicators=rows[:,4:]
        valid=np.isfinite(indicators)
        extra=w@np.where(valid,indicators,0)/(w@valid+3.)
        return np.r_[basic,extra,max(0.,7-gap)/7.]
    h,a=pair
    f,g=single(h),single(a)
    return np.r_[rating[h]-rating[a],f+g,f-g]
def build(ms,games,rows,hyb):
    hist=defaultdict(list)
    for m in ms:
        if m.score is None:continue
        vals=None if not m.panel else [x[1:4] for x in m.panel['real']]
        hist[m.league].append((m.day,m.league,m.week,m.clubs,m.score,vals))
    dom=[]
    for r,u,v in zip(games,hyb,rows):
        dom.append(dict(d=r.day,cut=v['corte'],lg=r.league,wk=r.week,id=r.panel['key'],clubs=r.clubs,
          names=[r.panel['local'],r.panel['visita']],y=r.score,H=u,V2=v,real=r.panel.get('real')))
        assert max(u.get('hasta') or '',v['hasta'])<v['corte']<=r.day
    data_eur=read(V/'paso11/resultados/torneos.json')
    euro=[];events=[]
    for g in prior_europe():
        events.append((g['fecha'],g['liga'],0,tuple(g['ids']),tuple(g['goles']),None))
    assert len(events)==396
    for lg,t in data_eur['copas'].items():
        for r in t['partidos']:
            real=None
            if r['goles']:
                events.append((r['fecha'],lg,r['jornada'],tuple(r['ids']),tuple(r['goles']),[r['stats'][k][:3] for k in (0,1)]))
                real=[[r['goles'][k],*r['stats'][k][:9]] for k in (0,1)]
            if r['jornada']<2:continue
            z=r['previa']
            assert z['hasta']<z['corte']<=r['fecha']
            euro.append(dict(d=r['fecha'],cut=z['corte'],lg=lg,wk=r['jornada'],id=r['id'],clubs=tuple(r['ids']),names=r['equipos'],y=r['goles'],EU=z,real=real))
    euro.sort(key=lambda r:(r['y'] is None,r['cut'],r['d'],r['id']))
    assert len(dom)==1440 and len(euro)==342
    events.sort()
    for lg in hist:hist[lg].sort()
    for cohort,past in [(dom,hist),(euro,None)]:
        batches=defaultdict(list)
        for r in cohort:batches[r['cut'],r['lg'],r['wk']].append(r)
        for (cut,lg,wk),batch in batches.items():
            context=strength(events if past is None else past[lg],cut,lg,wk)
            for r in batch:r['x']=history_vector(r['clubs'],context)
    return dom,euro

# El soporte incluye resultados raros. Se estima la distribución completa, sin imponer el top 3.
B=np.array([np.minimum(L+R,8)*.5,np.clip(L-R,-5,5)*.5,MASS,(L==1)&(R==1),(L+R==0),
            (L+R==1),np.minimum(abs(L-R),4),(L+R==2)&(L!=R),np.minimum((L+R-3)**2,12)/4.],float)
B-=B.mean(1,keepdims=True)
K=len(B)
B2=(B[:,None,:]*B[None,:,:]).reshape(K*K,-1)
def design(x,mu,level):
    total=mu.sum(1)-3
    spread=mu[:,0]-mu[:,1];strength=x[:,0];z=x[:,1:11];d=x[:,11:]
    pairs=[(i,'const'+str(i),np.ones(len(x))) for i in range(K)]
    if level>=1:
        pairs+= [(0,'goles',total),(1,'diferencia',spread),(2,'paridad',abs(spread)-1),(2,'ritmo',total),
                 (1,'elo',strength),(1,'forma',d[:,2]),(0,'ataque',z[:,0]),(0,'defensa',z[:,1]),
                 (3,'goles11',total),(3,'equilibrio11',abs(spread)-1),(6,'ventaja',abs(strength)-.7)]
    if level>=2:
        pairs+= [(1,'tiros',d[:,5]),(1,'puerta',d[:,6]),(1,'corners',d[:,7]),(0,'volumen',z[:,8]),
                 (2,'empates',z[:,3]*2),(2,'presion',abs(d[:,5])),(2,'sin_anotar',z[:,4]*2),
                 (2,'descanso',z[:,9]),(1,'cansancio',d[:,9]),(2,'balance_elo',abs(strength)),
                 (1,'defensa_relativa',d[:,1]),(1,'ataque_relativo',d[:,0])]
    f=np.zeros((len(x),K,len(pairs)))
    for j,(k,_,a) in enumerate(pairs):f[:,k,j]=np.clip(a,-2.5,2.5)
    return f,[s for _,s,_ in pairs]
def apply(logbase,F,b):
    l=logbase+np.einsum('nki,i->nk',F,b)@B
    p=np.exp(l-l.max(1,keepdims=True))
    return p/p.sum(1,keepdims=True)
def fit(lb,F,t,penalty):
    beta=np.zeros(F.shape[2])
    for _ in range(22):
        p=apply(lb,F,beta)
        mean=p@B.T
        cov=(p@B2.T).reshape(len(p),K,K)-mean[:,:,None]*mean[:,None,:]
        G=np.einsum('nki,nk->i',F,mean-B[:,t].T)+penalty*beta
        H=np.einsum('nki,nkj->ij',F,cov@F)+np.eye(len(beta))*penalty
        step=np.linalg.solve(H,G)
        beta-=step
        if np.max(abs(step))<1e-8:break
    assert np.max(abs(step))<1e-6
    return beta
