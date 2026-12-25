"""Validación cronológica del híbrido desde J2. No necesita parámetros del cierre de temporada."""
from collections import defaultdict
from copy import copy
from datetime import date,timedelta
import json
import numpy as np
import actual as a
import aprendizaje as fit
import marcador
import jornadas
import copas
from contexto import Context
from previa_sim import reconcile

FOLDER=a.OUT.parent/('temporada_completa_'+a.SEASON)
GOALS=[(family,p,t,c) for family in ('forma','contexto','defensa') for p in (.65,2.)
       for t,c in ((.8,.95),(1.,1.15),(1.25,1.35))]
STATS=[('general',2.),('ritmo',.5),('ritmo',3.),('balance',1.),('base',2.)]
# Valores de arranque para los primeros partidos. Se reducen al crecer la muestra.
START=np.array([[1.51,13,4.5,5.4,11.5,2,.10,1.8,3.4,3.],[1.23,11.6,4.1,4.6,11.5,2.3,.12,1.6,3.,3.]])
def identity(g):
    return '|'.join(a.matchkey(g))

def make_rows(games):
    rows=[]
    expected={identity(g) for g in games if not g.get('sinPrevia')}
    for folder,league in a.FOLDERS.items():
        targets=[g for g in games if g['liga']==league and not g.get('sinPrevia')]
        fixtures,_,_=jornadas.calendar(folder,True)
        observed={m.key:m for m in fixtures}
        acts=a.read(folder,'players')
        context=Context(folder,a.CACHE/'contexto.json',acts,a.identity)
        original=defaultdict(list)
        for m in fixtures:
            context.add(m.key,m.row)
            for club in m.key[1:]:
                original[club].append((m,context.teams[club][-1]))
        group=defaultdict(list)
        for g in targets:
            day=min(g['fecha'],str(a.TODAY+timedelta(days=1)))
            group[(day,g['jornada'])].append(g)
            if g['real']:
                obs=observed[a.matchkey(g)[1:]]
                assert obs.week==g['jornada'] and np.array_equal(g['real'],obs.values)
        vec={m.key:[a.vector(m.values,m.row,i) for i in [0,1]] for m in fixtures}
        for (day,week),batch in sorted(group.items()):
            past=jornadas.previous(fixtures,week,day)
            if not past:raise ValueError('Sin jornada inicial para '+league+' '+day)
            state=defaultdict(float)
            history=defaultdict(list)
            for m in past:
                h,v=m.key[1:]
                expected_home=1/(1+np.exp(np.clip(state[v]-state[h]-.22,-6,6)))
                score=m.values[:,0]
                delta=.26*((.5+.5*np.sign(score[0]-score[1]))-expected_home)
                state[h]+=delta
                state[v]-=delta
                for i,t in enumerate((h,v)):
                    z=vec[m.key]
                    history[t].append((np.r_[z[i],z[1-i]],i==0,m.day))
            schedule=fit.opponents([(m.day,m.key[1:],m.values) for m in past],day)
            level=(np.sum([m.values for m in past],axis=0)+START*18)/(len(past)+18)
            for g in batch:
                pair=[];rates=[];seen=[]
                for i,club in enumerate([g['local'],g['visita']]):
                    prev=history[club]
                    seen.append(len(prev))
                    if prev:
                        z=a.features(prev,i==0,day,state[club])
                        context.teams[club]=[r for m,r in original[club] if m.week<week and m.day<day]
                        ctx,_=context.before(club,day)
                        pair.append(np.r_[z,ctx,schedule[club]])
                        r=np.array([p[0] for p in prev])
                        rates.append((r[:,0:10].sum(axis=0)+level.mean(0)*5)/(len(r)+5))
                        rates.append((r[:,13:23].sum(axis=0)+level.mean(0)*5)/(len(r)+5))
                    else:
                        pair.append(None)
                        rates.extend([level.mean(0),level.mean(0)])
                # Cuando un equipo aún no ha jugado, se usa la media regularizada sin inventar un partido.
                mu=np.stack([(rates[0]+rates[3])/2,(rates[2]+rates[1])/2])*(level/level.mean(0))**.7
                features=None
                if min(seen):
                    leagues=[int(f==folder) for f in a.FOLDERS]
                    features=np.stack([np.r_[1-i,leagues,pair[i],pair[1-i]] for i in (0,1)])
                    assert np.isfinite(features).all() and features.shape==(2,267)
                rows.append((g,features,reconcile(mu),dict(fecha=max(m.day for m in past),liga=len(past),equipo=seen)))
    assert {identity(r[0]) for r in rows}==expected
    return sorted(rows,key=lambda r:a.matchkey(r[0])[1:])

def chronological_mask(days,weeks,leagues,completed,day,week,league):
    return completed&(days<day)&((leagues!=league)|(weeks<week))

def weights(loss,temp):
    z=loss-loss.min(axis=0)
    w=np.exp(-np.clip(z/temp,0,40))
    return w/w.sum(axis=0)

def walk(rows):
    games=[r[0] for r in rows]
    days=np.array([g['fecha'] for g in games])
    weeks=np.array([g['jornada'] for g in games])
    leagues=np.array([g['liga'] for g in games])
    done=np.array([bool(g['real']) for g in games])
    usable=np.array([r[1] is not None for r in rows])
    x=np.array([r[1] if r[1] is not None else np.zeros((2,267)) for r in rows])
    y=np.array([g['real'] if g['real'] else np.zeros((2,10)) for g in games])
    general=np.array([r[2] for r in rows])
    z=[fit.stat_features(x,a.layout,k) for k,_ in STATS]
    groups=defaultdict(list)
    for i,g in enumerate(games):
        groups[g['fecha'],g['jornada'],g['liga']].append(i)
    gl=np.zeros((len(rows),len(GOALS)+1))
    sl=np.zeros((len(rows),len(STATS)+1,10))
    fitted=np.zeros(len(rows),bool)
    output={}
    for (day,week,league),batch in sorted(groups.items()):
        train=chronological_mask(days,weeks,leagues,done,day,week,league)&usable
        count=int(train.sum())
        idx=np.array([i for i in batch if usable[i]],int)
        valid=train&fitted
        for i in batch:
            output[i]=general[i].copy()
            rows[i][3].update(entrenamiento=count,validacion=int(valid.sum()),corte=max(days[train],default=None))
        if count<70 or not len(idx):continue
        yy=y[train];xx=x[train]
        # La jornada objetivo no interviene en la estimación ni en el peso de los candidatos.
        sm=weights(sl[valid].sum(axis=0),2.5+.1*np.sqrt(valid.sum()))
        gm=weights(gl[valid].sum(axis=0),2.5+.1*np.sqrt(valid.sum()))
        stats=[general[idx]]
        for data,(_,pen) in zip(z,STATS):
            model=fit.fit(data[train],yy,data.shape[-1],pen)
            stats.append(fit.apply(model,data[idx]))
        stats=np.maximum(.001,np.stack(stats,axis=1))
        scorers=[general[idx,:,0]]
        cache={}
        for family,pen,t,c in GOALS:
            if (family,pen) not in cache:cache[family,pen]=marcador.train(xx,yy,family,pen)
            scorers.append(marcador.estimate(cache[family,pen],x[idx],t,c))
        rates=np.clip(np.stack(scorers,axis=1),.08,6.)
        pred=np.einsum('nbik,bk->nik',stats,sm)
        pred[:,:,0]=np.einsum('nbi,b->ni',rates,gm)
        for j,i in enumerate(idx):
            output[i]=reconcile(pred[j])
        # Registrar la pérdida solo después de cerrar las predicciones de todo el grupo.
        scores=rates.reshape(-1,2)
        targets=np.repeat(y[idx,:,0],rates.shape[1],axis=0)
        grid,p=marcador.distribution(scores)
        top=grid[np.argsort(-p,axis=1,kind='stable')[:,:3]]
        hit=(top==targets[:,None,:]).all(axis=2).any(axis=1)
        gl[idx]=(a.score_loss(scores,targets)-.6*hit).reshape(len(idx),-1)
        err=np.abs(stats-y[idx,None,:,:])
        denom=np.maximum(1,yy.mean(axis=(0,1)))
        sl[idx]=(err/denom-.18*(np.floor(stats+.5)==y[idx,None,:,:])).mean(axis=2)
        fitted[idx]=done[idx]
    return output

def bases(games):
    rows=make_rows(games)
    mu=walk(rows)
    # Entrenar el residuo de copas sobre pronósticos móviles de Ajustado, sin la base Estilo.
    proxies=[]
    for i,(g,x,fallback,meta) in enumerate(rows):
        rec=dict(g,estimacion=mu[i].tolist(),corteMovil=meta)
        rec.pop('estilo',None)
        proxies.append(rec)
    cups,_,_=copas.read_cups(a,games)
    out={}
    for g,estimate,info,n in copas.train(proxies,cups):
        until=max([g['corteMovil']['fecha'],g['corteMovil']['corte'] or '']+[m['fecha'] for m in info if m['n']])
        assert until<g['fecha']
        out[identity(g)]=dict(medias=g['estimacion'],goles=estimate[:,0].tolist(),hasta=until,datos=g['corteMovil'])
    return out

def panel():
    allgames=[]
    for f,league in a.FOLDERS.items():
        played,future,_=jornadas.calendar(f,True)
        for m in played+future:
            if not m.values is None or (date.fromisoformat(m.day)-a.TODAY).days<=35:
                allgames.append(dict(liga=league,fecha=m.day,local=m.home,visita=m.away,
                      jornada=m.week,sinPrevia=m.week<2,real=m.values.astype(int).tolist() if m.values is not None else None))
    return allgames

if __name__=='__main__':
    import previa_fuentes as pf
    FOLDER.mkdir(exist_ok=True,parents=True)
    games=panel()
    print('Partidos',len(games),flush=True)
    out=bases(games)
    pf.write(FOLDER/'bases.json',out)
    print('Cálculos completos',len(out),flush=True)
