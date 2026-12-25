"""R2.1. Contrastes de titularidad con referencia Poisson fija por encuentro."""
from dataclasses import dataclass
from collections import Counter,defaultdict
import numpy as np
from .datos import require,c,sign_probs

DECAY=.72
RIDGE=12.
MIN=5
WINDOW=12

@dataclass
class Form:
    history:int
    options:list
    starters:dict
    usage:dict
    names:dict
    counts:Counter

def forms(records,unavailable=frozenset()):
    """Solo se aceptan fichas ya conocidas del equipo. Bloques compatibles de dos onces previos."""
    history=records[-WINDOW:][::-1]
    if not history:return Form(0,[],{},{},{},Counter())
    weights=DECAY**np.arange(len(history));weights/=weights.sum()
    names={};uses=Counter();counts=Counter();pool=[]
    for team,w in zip(history,weights):
        for pid,name in team.players.items():names.setdefault(pid,name)
        counts.update(team.xi.keys())
        for pid in team.played:uses[pid]+=float(w)
        back=frozenset(pid for pid,pos in team.xi.items() if pos<=1)
        front=frozenset(team.xi)-back
        formation=tuple(Counter(team.xi.values())[k] for k in range(4))
        require(len(team.xi)==11 and formation[0]==1,'Once histórico inválido')
        pool.append((back,front,formation,float(w)))
    options=Counter()
    for back,front,f,w in pool:
        for b2,f2,g,u in pool:
            if f==g and not (back&f2 or b2&front):
                line=back|f2
            else:line=back|front
            if not line&unavailable:options[tuple(sorted(line))]+=w*u
    total=sum(options.values())
    start={p:0. for p in names}
    out=[]
    for line,mass in sorted(options.items()):
        prob=mass/total
        out.append((line,prob))
        for pid in line:start[pid]+=prob
    if out:require(abs(sum(start.values())-11)<1e-8,'Probabilidades del once')
    return Form(len(history),out,start,{k:uses[k] for k in names},names,counts)

def candidates(past):
    apps=defaultdict(Counter);n=Counter();roles=defaultdict(Counter)
    for record in past:
        for team,group in zip(record.game.sides,record.squads):
            n[team]+=1
            for pid,pos in group.xi.items():
                apps[team][pid]+=1
                roles[team,pid][pos]+=1
    return {key:(apps[key[0]][key[1]]/n[key[0]],min(counts,key=lambda k:(-counts[k],k)),
                 apps[key[0]][key[1]],n[key[0]]-apps[key[0]][key[1]])
            for key,counts in sorted(roles.items())
            if min(apps[key[0]][key[1]],n[key[0]]-apps[key[0]][key[1]])>=MIN}

def solve(x,y,mu,pos):
    """Minimizar devianza regularizada. Ataque y concesión de cada club en el mismo diseño."""
    n=len(pos)
    penalty=2*np.eye(2*n)
    for k in range(2):
        for role in range(4):
            idx=np.flatnonzero(np.asarray(pos)==role)+k*n
            if len(idx):penalty[np.ix_(idx,idx)]-=1./len(idx)
    penalty*=RIDGE
    b=np.zeros(2*n)
    for _ in range(40):
        rate=mu*np.exp(x@b)
        gradient=x.T@(rate-y)+penalty@b
        step=np.linalg.solve((x.T*rate)@x+penalty,gradient)
        b-=step
        if abs(step).max()<1e-10:break
    else:raise ArithmeticError('No convergió el ajuste de plantilla')
    require(np.isfinite(b).all(),'Coeficientes no finitos')
    return np.column_stack([b[:n],b[n:]])

def fit(target,prior):
    require(all(target.prior(x.game) for x in prior),'Se recibió historia no admisible')
    data=[x for x in prior if x.base is not None]
    active=candidates(data)
    n=len(active)
    if not n:return {}
    z=np.zeros((2*len(data),n))
    for j,((team,pid),(center,*_)) in enumerate(active.items()):
        for i,x in enumerate(data):
            if team in x.game.sides:
                ix=x.game.sides.index(team)
                z[2*i+ix,j]=int(pid in x.squads[ix].xi)-center
    features=np.hstack([z,z[np.arange(len(z))^1]])
    target_y=np.array([x.goals for x in data],float).ravel()
    mu=np.array([x.base.mu for x in data],float).ravel()
    coeffs=solve(features,target_y,mu,[val[1] for val in active.values()])
    return {key:(*active[key],*map(float,b)) for key,b in zip(active,coeffs)}

def offsets(team,line,model):
    values=np.zeros(2)
    for (club,pid),(freq,role,on,off,att,con) in model.items():
        if club==team:
            delta=int(pid in line)-freq
            values[0]+=att*delta
            values[1]+=con*delta
    return tuple(map(float,values))

def scenarios(teams,forms,model,announced=None):
    opts=[f.options for f in forms]
    if announced is not None:
        require(len(announced)==2 and all(len(set(x))==len(x)==11 for x in announced) and not set(announced[0])&set(announced[1]),'No son 22 titulares distintos')
        opts=[[(tuple(sorted(side)),1.)] for side in announced]
    if not all(opts):return np.zeros((1,2)),np.ones(1),0
    groups=[]
    for team,options in zip(teams,opts):
        groups.append([(set(line),prob,offsets(team,line,model)) for line,prob in options])
    merged=Counter();count=0
    for h,hp,(att,con) in groups[0]:
        for a,ap,(attack,allow) in groups[1]:
            if h&a:continue
            merged[(att+allow,attack+con)]+=hp*ap
            count+=1
    if not merged:return np.zeros((1,2)),np.ones(1),0
    values=np.asarray(list(merged),float)
    weights=np.array(list(merged.values()),float)
    weights/=weights.sum()
    require(count<=100000 and np.isclose(weights.sum(),1),'Masa o presupuesto inválido')
    return values,weights,count

def matrix(mu,delta,weights):
    lam=np.asarray(mu)[None,:]*np.exp(delta)
    a=np.exp(np.log(lam[:,:,None])*c.AX-c.LOGFAC-lam[:,:,None])
    a/=a.sum(axis=2,keepdims=True)
    result=(a[:,0,:].T*weights)@a[:,1,:]
    require(abs(result.sum()-1)<1e-10 and np.min(result)>=0,'Distribución de goles inválida')
    return result

def predict(target,ref,forms,model,official=None):
    delta,w,n=scenarios(target.sides,forms,model,official)
    m=c.poisson(ref.mu);p=np.array(c.calibrated(ref.raw))
    if not np.any(delta):return m,p,n,1
    alternative=matrix(ref.mu,delta,w)
    uefa=matrix(ref.uefa,delta,w)
    return alternative,np.asarray(c.calibrated(sign_probs(uefa))),n,len(w)
