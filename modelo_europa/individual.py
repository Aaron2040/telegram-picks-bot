"""Proyecciones por futbolista, condicionadas a jugar. No se usa el once del objetivo."""
from collections import defaultdict
import numpy as np
from entrenar import fit,apply

NAMES=('shots','sot','fouls_committed','yellow','assists','fouls_suffered')

def ordinal(x,y,test):
    """Regresión acumulativa regularizada para P(conteo >= k) y mediana discreta.
    Ajustar solo con el tramo anterior al día de la consulta.
    """
    m=x.mean(axis=0);s=np.maximum(.001,x.std(axis=0))
    def design(data):
        z=np.clip((data-m)/s,-3,3)
        return np.column_stack([np.ones(len(z)),z,np.maximum(z,0)])
    t=design(x);v=design(test)
    labels=(y[:,:,None]>=np.arange(1,11)).reshape(len(y),-1).astype(float)
    prior=np.eye(t.shape[1])*len(t)*.2
    prior[0,0]=0
    raw=v@np.linalg.solve(t.T@t+prior,t.T@labels)
    cumulative=np.minimum.accumulate(np.clip(raw.reshape(len(v),6,10),0.,1.),axis=-1)
    cumulative[:,1,:]=np.minimum(cumulative[:,1,:],cumulative[:,0,:])
    return (cumulative>=.5).sum(-1),cumulative[:,:,0]

def panel(a,queries):
    # Estimar solo para jugadores observados en las cinco jornadas anteriores del club.
    examples=[]; targets=[]
    for f,league in a.FOLDERS.items():
        games=defaultdict(dict)
        for p in a.read(f,'players'):
            k=a.identity(f,p)
            if not f'{a.YEAR}-07-01'<=k[0]<=str(a.TODAY):continue
            if not all(p.get(s) for s in NAMES):continue
            name=k[1 if p['side']=='H' else 2]
            pos=p.get('position','').split('-')[0]
            values=[int(p[s]) for s in NAMES]
            values.extend([p.get('starter')=='1',float(p.get('minutes') or 0)/90,int(bool(p.get('minutes'))),
                pos=='G',pos in ('CD','LB','RB','SW'),pos in ('F','CF','LF','RF'),pos=='AM'])
            games[k].setdefault(name,{})[p['player_id']]=(p['name'],np.asarray(values,dtype=float))
        req={(g['fecha'],g['local'],g['visita']):g for _,g in queries if g['liga']==league}
        hist=defaultdict(list)
        for k in sorted(set(games)|set(req)):
            day,home,away=k
            for team in (home,away):
                past=hist[team]
                if past:assert past[-1][0]<day
                now=games.get(k,{}).get(team,{})
                if len(past)>=3:
                    recent=past[-5:]
                    for pid in sorted(set().union(*(set(v) for _,v in recent))):
                        obs=[v[pid] for _,v in past if pid in v]
                        last=[v[pid][1] for _,v in recent if pid in v]
                        career=np.array([v for _,v in obs])
                        vector=np.concatenate((career.mean(0),np.mean(last,0)[:9],
                                [team==home,len(last)/len(recent),len(obs)/len(past),np.log1p(len(obs)),
                                 pid in past[-1][1]]))
                        if pid in now:examples.append((day,vector,now[pid][1][:6]))
                        if k in req:targets.append((req[k],team,obs[-1][0],pid,vector))
            if k in games:
                for team in (home,away):hist[team].append((day,games[k].get(team,{})))
    if not targets or len(examples)<30:
        for _,g in queries:
            for row in g['players']:row.pop()
        return {}
    dates=np.array([e[0] for e in examples])
    X=np.stack([e[1] for e in examples])
    Y=np.stack([e[2] for e in examples])
    selected={}
    # Mismo corte para todos los encuentros del día. Los partidos futuros usan todo lo finalizado.
    index=defaultdict(list)
    for g,team,name,pid,x in targets:
        cutoff=min(g['fecha'],str(a.TODAY+a.timedelta(days=1)))
        index[cutoff].append((g,team,name,pid,x))
    for cutoff,rows in sorted(index.items()):
        mask=dates<cutoff
        if mask.sum()<100:continue
        model=fit(X[mask],Y[mask],X.shape[-1],.55)
        query=np.stack([v[4] for v in rows])
        values=apply(model,query)
        medians,chance=ordinal(X[mask],Y[mask],query)
        values[:,1]=np.minimum(values[:,0],values[:,1])
        for (g,team,name,pid,_),v,med,prob in zip(rows,values,medians,chance):
            selected[(id(g),team,pid)]=(v,med,prob)
    for _,g in queries:
        for row in g['players']:
            team,_,metrics,pid=row
            pred=selected.get((id(g),team,pid))
            row.pop()
            if pred is None:continue
            for i,p in enumerate(metrics):
                p.append(p[0])
                p[0]=round(float(pred[0][i]),3)
                p.extend([int(pred[1][i]),round(float(pred[2][i]),4)])
    return dict(filas=len(dates),desde=str(min(dates)),hasta=str(max(dates)),variables=X.shape[-1])
