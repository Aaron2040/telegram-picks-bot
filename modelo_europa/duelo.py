"""Estimación prepartido de ataque y defensa con regularización y validación temporal."""
import hashlib
from collections import defaultdict
from datetime import date
import json
import numpy as np

# Peso equivalente en partidos de la media de liga, semivida en días,
# peso de los goles observados y sensibilidad a las diferencias entre clubes.
GRID=[(prior,decay,weight,sensitivity) for prior,decay in [(4,60),(2,32),(7,120)]
      for weight in (.35,.65) for sensitivity in (1.,1.45,1.85)]

def candidates(g,history):
    clubs=sorted({t for row in history+[g] for t in (row['local'],row['visita'])})
    idx={t:i for i,t in enumerate(clubs)}
    n=len(clubs)
    order=history+[g]
    def step(row,side):
        other=1-side
        home,away=idx[row['local']],idx[row['visita']]
        x=np.zeros(n*2+2)
        x[(home,away)[side]]=1
        x[n+(home,away)[other]]=1
        x[-2+side]=1
        return x
    design=np.array([step(row,i) for row in order for i in [0,1]])
    x,q=design[:-2],design[-2:]
    center=np.log([1.55,1.24])
    if not history:return np.tile(np.exp(center),(len(GRID),1))
    vals=np.array([v for h in history for v in h['real']],float)
    goals=vals[:,0]
    threat=vals[:,2]*.24+vals[:,1]*.026+vals[:,3]*.01
    gap=np.repeat([(date.fromisoformat(g['fecha'])-date.fromisoformat(h['fecha'])).days for h in history],2)
    intercept=np.tile(center,len(history))
    ctx=g.get('estilo',g).get('contexto',[])
    rates=[]
    last=None
    for prior,decay,weight,sensitivity in GRID:
        if last!=(prior,decay,weight):
            last=(prior,decay,weight)
            exposure=np.exp2(-gap/decay)
            y=goals*weight+(1-weight)*threat
            penalty=np.diag([prior*1.4]*(2*n)+[12.,12.])
            beta=np.zeros(2*n+2)
            for _ in range(8):
                mu=np.exp(np.clip(intercept+x@beta,-3,2.2))
                grad=x.T@(exposure*(y-mu))-penalty@beta
                hessian=(x.T*(exposure*mu))@x+penalty
                delta=np.linalg.solve(hessian,grad)
                beta+=delta
                if np.max(np.abs(delta))<1e-6:break
            base=center+beta[-2:]
            difference=q[:,:-2]@beta[:-2]
        prediction=np.exp(base+np.clip(difference*sensitivity,-1.45,1.08))
        if len(ctx)==2:
            for i in (0,1):
                attack,defence=ctx[i],ctx[1-i]
                if attack.get('xg') is not None and defence.get('xga') is not None:
                    confidence=min(8,attack.get('n',0),defence.get('n',0))/8
                    projection=np.sqrt(max(.01,attack['xg']*defence['xga']))
                    prediction[i]+=.18*confidence*(projection-prediction[i])
        rates.append(np.clip(prediction,.18,4.8))
    return np.array(rates)

def evaluate_candidates(rates,truth):
    # Propiedad de la Poisson. La constante de cada marcador se cancela al comparar parámetros.
    loss=(rates-truth*np.log(rates)).sum(axis=1)
    k=np.arange(10)
    logfactorial=np.cumsum(np.log(np.maximum(k,1)))
    lp=np.log(rates)[:,:,None]*k-logfactorial
    order=(lp[:,0,:,None]+lp[:,1,None,:]).reshape(len(rates),-1)
    best=np.argsort(-order,axis=1,kind='stable')[:,:5]
    hit=(best==int(truth[0]*10+truth[1])) if max(truth)<10 else np.zeros_like(best,dtype=bool)
    return loss-.30*hit.any(1)-.10*hit[:,:3].any(1)

def choose(history):
    if not history:return 0
    # Regularización contra cambios bruscos al principio de la temporada.
    scores=np.sum(history,axis=0)+np.array([0 if i==0 else 1 for i in range(len(GRID))])
    return int(np.argmin(scores))

def train(games,cutoff):
    learned=[]
    for g in sorted(games,key=lambda r:(r['fecha'],r['liga'],r['local'],r['visita'])):
        day,league,week=g['fecha'],g['liga'],g['jornada']
        prior=[x for x in learned if x[0]['fecha']<day and (x[0]['liga']!=league or x[0]['jornada']<week)]
        records=[h for h,_ in prior if h['liga']==league]
        if g.get('sinPrevia'):
            learned.append((g,None))
            continue
        # Bloque final con selección congelada. La fuerza de cada club solo usa jornadas anteriores.
        calibration=[loss for h,loss in prior if loss is not None and (not g.get('real') or h['fecha']<cutoff)]
        ix=choose(calibration)
        rr=candidates(g,records)
        yield g,rr[ix],ix,len(records),len(calibration)
        if g.get('real'):
            learned.append((g,evaluate_candidates(rr,np.array(g['real'])[:,0])))

def summary(games,profile):
    report=dict(n=0,top1=0,top3=0,top5=0,signo=0,uno=0)
    unique=set()
    for g in games:
        p=g.get(profile) if profile else g
        if not p or not g.get('real') or g.get('sinPrevia'):continue
        scores=[(v['local'],v['visita']) for v in p['marcadores']+p.get('alternativas',[])]
        truth=tuple(v[0] for v in g['real'])
        report['n']+=1
        report['uno']+=int(scores[0]==(1,1))
        for k in (1,3,5):report['top'+str(k)]+=int(truth in scores[:k])
        report['signo']+=int(np.argmax(p['probabilidad'])==1+np.sign(truth[1]-truth[0]))
        unique.add(scores[0])
    return {**report,'distintos':len(unique)}

def enrich(a,data):
    games=data['historial']+data['games']
    cutoff=min((g['fecha'] for g in data['games'] if g.get('real')),default=data['updated'])
    for g,rates,i,prior,cal in train(games,cutoff):
        seed=int.from_bytes(hashlib.sha256(('duelo|'+'|'.join(a.matchkey(g))).encode()).digest()[:5],'big')
        src=g.get('estilo',g)
        mu=np.array(src['estimacion'],float)
        mu[:,0]=rates
        mu[:,2]=np.maximum(mu[:,2],rates)
        mu[:,1]=np.maximum(mu[:,1],mu[:,2])
        mu[:,8]=np.minimum(mu[:,8],mu[:,1]-mu[:,2])
        mu[:,9]=mu[::-1,2]-rates[::-1]
        sim=a.simulate(mu,seed,data['size'],goals_only=True)
        picks=a.top_scores(sim,5)
        assert len(picks)==5
        prob=np.bincount(a.result(sim[:,:,0]),minlength=3)/len(sim)
        goal_range=np.quantile(sim[:,:,0].sum(axis=1),[.1,.9],method="inverted_cdf").astype(int)
        g['duelo']=dict(key='d'+str(seed),estimacion=mu.tolist(),marcadores=picks[:3],alternativas=picks[3:],
                        probabilidad=prob.tolist(),parametros=GRID[i],previos=prior,entrenamiento=cal,
                        intervaloGoles=goal_range.tolist(),hasta=src['hasta'])
    recent=data['games']
    data['pruebaDuelo']={'corte':cutoff,'todos':summary(games,'duelo'),'recientes':summary(recent,'duelo'),
                        'original':summary(recent,'base'),'ajustado':summary(recent,None),'estilo':summary(recent,'estilo')}
    return data['pruebaDuelo']

if __name__=='__main__':
    import actual as a
    data=json.loads(a.OUT.read_bytes())
    print(enrich(a,data),flush=True)
    path=a.OUT.with_name('duelo_'+a.SEASON+'.json')
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
