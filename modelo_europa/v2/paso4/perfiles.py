"""Fuentes y perfiles de equipo construidos solo con partidos anteriores."""
from collections import defaultdict, Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import sys, csv, json, math, hashlib
import numpy as np

ROOT=Path(__file__).resolve().parent
P3=ROOT.parent/'paso3'
sys.path.insert(0,str(P3))
from observaciones import (a, inv, P2, FINAL, FREEZE, SNAP, read, collect, historical, LEAGUES,
                           matches, integrity)
from entrenar_bloques import blocks, fixed_baseline, BASE
from nucleo import features
OUT=ROOT/'resultados'

def frozen():
    base=integrity()
    assert base==read(P3/'resultados/integridad.json')
    for p in P3.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            base[str(p.relative_to(P3.parent))]=hashlib.sha256(p.read_bytes()).hexdigest()
    return base

def save(f,x):
    OUT.mkdir(exist_ok=True)
    (OUT/f).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')

def table(f,rows):
    with (OUT/f).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader()
        w.writerows(rows)

@dataclass(frozen=True)
class Side:
    possession:float|None=None
    goals:int|None=None
    keeper:str|None=None
    saves:int|None=None
    faced:int|None=None

def possessions(p):
    if (inv.pair(p) and all(0<float(v)<100 for v in p)
            and abs(sum(map(float,p))-100)<.51):
        return tuple(float(v)/100 for v in p)
    return (None,None)

def players_and_ball(ms):
    raw=defaultdict(set)
    goalies=defaultdict(list)
    for f in a.FOLDERS:
        for r in a.read(f,'results'):
            if not inv.pair((r['home_target'],r['away_target']),True):continue
            raw[f,a.identity(f,r)].add(tuple(r.get(w+'_'+s) for s in
                        ('possession','saves','xgot','target') for w in ('home','away'))+
                        (r['ft_home'],r['ft_away']))
        for p in a.read(f,'players'):
            if p['position'] in ('G','GK') and p.get('minutes') and float(p['minutes'])>0:
                goalies[f,a.identity(f,p),p['side']].append(p)
    hist=historical()
    obs={}
    counts=defaultdict(Counter)
    for i,m in enumerate(ms):
        if m.score is None:continue
        c=LEAGUES[m.league][:3]
        cnt=counts[m.season,m.league]
        cnt['partidos']+=1
        if m.season!=2026:
            r=hist.get((c,m.day,*m.clubs))
            if not r:continue
            goals=r['home_score'],r['away_score']
            if not inv.pair(goals,True) or tuple(map(float,goals))!=m.score:continue
            pos=possessions((r['possession_home'],r['possession_away']))
            if pos[0] is not None:
                obs[i]=tuple(Side(p) for p in pos)
                cnt['posesion']+=1
            continue
        key=LEAGUES[m.league],(m.day,m.panel['local'],m.panel['visita'])
        assert len(raw[key])==1
        row=next(iter(raw[key]))
        assert tuple(map(int,row[8:]))==m.score
        pos=possessions(row[:2])
        cnt['posesion']+=int(pos[0] is not None)
        cnt['xgot']+=int(inv.pair(row[4:6]))
        own=m.panel.get('autogoles')
        assert inv.pair(own,True)
        cnt['autogoles']+=sum(own)
        net=[goals-own[w] for w,goals in enumerate(m.score)]
        sot=tuple(map(int,row[6:8]))
        assert all(0<=z<=sot[w] for w,z in enumerate(net))
        persons=[]
        for w,side in enumerate('HA'):
            group=goalies[(*key,side)]
            starters=[p for p in group if p.get('starter')=='1' and p.get('player_id')]
            kid=starters[0]['player_id'] if len(starters)==1 else None
            cnt['titulares_identificados']+=int(kid is not None)
            saves=faced=None
            if kid and len(group)==1:
                p=starters[0]
                if (inv.pair((p['saves'],p['goals_conceded']),True) and
                    p['saves']==row[2+w] and int(p['goals_conceded'])==m.score[1-w] and
                    int(p['saves'])+net[1-w]==sot[1-w]):
                    saves=int(p['saves'])
                    faced=sot[1-w]
                    cnt['actuaciones_coherentes']+=1
            persons.append(Side(pos[w],net[w],kid,saves,faced))
        obs[i]=tuple(persons)
    return obs,[dict(temporada=y,liga=l,**{k:d.get(k) for k in
        ('partidos','posesion','xgot','autogoles','titulares_identificados','actuaciones_coherentes')})
        for (y,l),d in sorted(counts.items())]

def extra_features(ms,series,obs):
    arrays={k:np.full((len(ms),2,d),np.nan) for k,d in [('F',2),('K',1),('P',2)]}
    memory=defaultdict(list)
    trace={}
    days=[date.fromisoformat(m.day).toordinal() for m in ms]
    for i,m in enumerate(ms):
        trace[i]=[]
        for w,club in enumerate(m.clubs):
            past=[(j,u,obs[j][u]) for j,u in memory[m.league,club] if
                  0<days[i]-days[j]<=540 and
                  (ms[j].season!=m.season or not m.week or ms[j].week<m.week)]
            def usable(k,j):
                return j in series[k] and series[k][j].asof<m.day
            def recent(data,limit=20):
                for rank,(j,u,p) in enumerate(reversed(data[-limit:])):
                    yield j,u,p,2**(-rank/10-(days[i]-days[j])/180)
            # Posesión media contraída hacia 50 %. No se imputa si no hay partidos.
            possession=[r for r in past if r[2].possession is not None]
            if possession:
                num,den=2.5,5.
                for j,u,p,z in recent(possession):
                    num+=p.possession*z
                    den+=z
                arrays['P'][i,w,0]=arrays['P'][i,1-w,1]=num/den-.5
            # Conversión con goles del propio equipo, sin acreditar autogoles.
            # La ventana excluye todos los partidos sin desglose verificable de autogoles.
            counts={}
            for ix,(key,center,shrink) in enumerate([('xg',1.,10.),('puerta',.30,35.)]):
                sub=[r for r in past if r[2].goals is not None and usable(key,r[0])]
                counts[key]=min(20,len(sub))
                ng=nt=0.
                for j,u,p,z in recent(sub):
                    ng+=z*p.goals
                    nt+=z*series[key][j].values[u]
                if nt>0:arrays['F'][i,w,ix]=math.log((ng+center*shrink)/(nt+shrink)/center)
            # Portero probable por frecuencia de titularidad en los últimos cinco partidos.
            # En empate gana el titular más reciente. Se usa su historial, nunca el acta objetivo.
            ids=[p.keeper for _,_,p in reversed(past[-5:]) if p.keeper]
            kid=Counter(ids).most_common(1)[0][0] if ids else None
            saved=attempts=0.
            appearances=0
            if kid:
                keeper=[r for r in past if r[2].keeper==kid and r[2].faced is not None]
                for j,u,p,z in recent(keeper):
                    saved+=z*p.saves
                    attempts+=z*p.faced
                    appearances+=int(p.faced>0)
                if attempts>0:arrays['K'][i,1-w,0]=(saved+35*.70)/(attempts+35)-.70
            trace[i].append(dict(ultimo_partido=ms[past[-1][0]].day if past else None,
              posesion=min(len(possession),20),definicion_xg=counts['xg'],definicion_puerta=counts['puerta'],
              portero_partidos=appearances,portero_estimado=kid))
        if i in obs:
            assert m.score is not None
            for w,club in enumerate(m.clubs):memory[m.league,club].append((i,w))
    return arrays,trace

def prepare(ms):
    series,rejected=collect(ms)
    obs,coverage=players_and_ball(ms)
    x,prior=features(ms,BASE[0])
    stats={}
    for s in ('xg','puerta'):
        versions,_=blocks(ms,x,series[s],s)
        stats[s]=versions
    extra,trace=extra_features(ms,series,obs)
    return x[:,:,:5],prior,stats,extra,trace,coverage
