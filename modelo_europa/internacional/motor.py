"""Pronósticos reproducibles con solo partidos terminados. Nunca comparte IDs entre clubes y selecciones."""
import math
from datetime import date
import numpy as np

def fit(matches,cut,neutral=False):
    # Poisson con enlace log y penalización L2 por ataque y por defensa.
    rows=[g for g in matches if g['goles'] is not None and g['fecha']<cut]
    index={t:i for i,t in enumerate(sorted({t for g in rows for t in g['ids']}))}
    n=len(index)
    if not n:raise ValueError('Falta historial')
    a=np.array([index[g['ids'][i]] for g in rows for i in (0,1)])
    b=a.reshape(-1,2)[:,::-1].ravel()
    y=np.array([s for g in rows for s in g['goles']])
    age=np.array([(date.fromisoformat(cut)-date.fromisoformat(g['fecha'])).days for g in rows])
    w=np.repeat(2.**(-age/(365 if neutral else 120)),2)
    base={}
    for k in sorted({g['liga'] for g in rows}):
        z=np.repeat([g['liga']==k for g in rows],2)*w
        rate=(z*y).reshape(-1,2).sum(0)/z[::2].sum()
        if neutral:rate[:]=rate.mean()
        base[k]=rate.clip(.55,2.6).tolist()
    offset=np.array([base[g['liga']] for g in rows]).ravel()
    u=np.zeros(n);v=np.zeros(n)
    for _ in range(60):
        for x,ii in ((u,a),(v,b)):
            mu=offset*np.exp(u[a]+v[b])
            grad=np.bincount(ii,w*(y-mu),minlength=n)-5*x
            x+=grad/(np.bincount(ii,w*mu,minlength=n)+5)
    return dict(n=len(rows),corte=cut,bases=base,coef={k:[float(u[i]),float(v[i])] for k,i in index.items()})

def rates(model,liga,ids):
    x,y=[model['coef'].get(i,[0,0]) for i in ids]
    home,away=model['bases'][liga]
    return np.clip([home*math.exp(x[0]+y[1]),away*math.exp(y[0]+x[1])],.12,5)

def forecast(mu):
    def pmf(l):
        p=np.array([l**i/math.factorial(i) for i in range(22)])
        return p/p.sum()
    joint=np.outer(*map(pmf,mu))
    scores=[dict(local=int(k//22),visita=int(k%22),probabilidad=float(joint.flat[k]))
            for k in np.argsort(-joint.ravel())[:5]]
    return dict(probabilidad=[float(x) for x in (np.tril(joint,-1).sum(),joint.trace(),np.triu(joint,1).sum())],
                estimacion=[[float(m)] for m in mu],marcadores=scores)

def train_friendlies(games,start,cut):
    chosen=[g for g in games if g['fecha']>=start and (g['goles'] is not None or g['fecha']>=cut)]
    models={}
    for g in chosen:
        end=min(g['fecha'],cut)
        if end not in models:models[end]=fit(games,end,True)
        m=models[end]
        g['previa']=dict(forecast(rates(m,'amistosos',g['ids'])),corte=end,
                         debut=any(i not in m['coef'] for i in g['ids']))
    return chosen,fit(games,cut,True)

def simulate(table,fixtures,final_pj,seed,split=None,samples=10000):
    """Partidos conocidos a doble vuelta o calendario UEFA. Parte de puntos publicados."""
    n=len(table)
    if not fixtures and not split:
        if any(t['pj']!=final_pj for t in table):raise ValueError('Faltan partidos')
        return []
    rng=np.random.default_rng(seed)
    pts,dg,gf=[np.tile(np.array([r[k] for r in table]),(samples,1)) for k in ('pts','dg','gf')]
    idx={r['id']:i for i,r in enumerate(table)}
    row=np.arange(samples)
    def add(i,j,mu):
        a,b=rng.poisson(mu,(samples,2)).T
        pts[row,i]+=3*(a>b)+(a==b)
        pts[row,j]+=3*(b>a)+(a==b)
        dg[row,i]+=a-b;dg[row,j]+=b-a
        gf[row,i]+=a;gf[row,j]+=b
    def ranking(group=None):
        keys=[rng.random(pts.shape),-gf,-dg,-pts]
        if group is not None:keys.append(group)
        return np.lexsort(keys,axis=1)
    played=np.array([r['pj'] for r in table])
    for a,b,mu in fixtures:
        i=idx[a];j=idx[b]
        add(i,j,mu)
        played[[i,j]]+=1
    group=None
    if split is not None:
        # Dinamarca: 22 fechas y dos grupos de 6 con arrastre de puntos.
        if n!=12 or not (played==22).all():raise ValueError('Fase danesa incompleta')
        ranks=ranking()
        group=ranks.argsort(axis=1)//6
        for start in [0,6]:
            for i in range(start,start+6):
                for j in range(start,start+6):
                    if i!=j:
                        h,a=ranks[:,i],ranks[:,j]
                        add(h,a,split[h,a])
        played+=10
    if not (played==final_pj).all():raise ValueError(f'Calendario incompleto {played}')
    positions=ranking().argsort(axis=1)+1
    result=[]
    for k,r in enumerate(table):
        rr=positions[:,k]
        result.append(dict(id=r['id'],equipo=r['equipo'],actual=r['pos'],pj=final_pj,pts=float(pts[:,k].mean()),
            puesto=float(rr.mean()),primero=float((rr==1).mean()),ocho=float((rr<=8).mean()),
            veinticuatro=float((rr<=24).mean())))
    result.sort(key=lambda r:r['puesto'])
    for i,r in enumerate(result,1):r['pos']=i
    return result
