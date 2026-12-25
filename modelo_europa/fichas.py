"""Fichas por ID de jugador, club y fecha. Pronósticos sin usar el once del partido."""
from collections import defaultdict,Counter
import json
import numpy as np
import actas

FIELDS=('shots','sot','fouls_committed','yellow','assists','fouls_suffered','goals')

def fit_goals(x,y,queries):
    # P(marca al menos un gol | participa), regresión logística regularizada.
    x=np.asarray(x,float)
    y=np.asarray(y,float)
    avg=x.mean(0)
    scale=np.maximum(.12,x.std(0))
    def design(arr):
        return np.column_stack([np.ones(len(arr)),np.clip((arr-avg)/scale,-4,4)])
    X=design(x)
    weights=np.zeros(X.shape[1])
    penalty=np.eye(len(weights))*30
    penalty[0,0]=.0001
    def sigmoid(t):
        return 1/(1+np.exp(-np.clip(t,-28,28)))
    for _ in range(24):
        p=sigmoid(X@weights)
        curvature=(X.T*(p*(1-p)))@X+penalty
        step=np.linalg.solve(curvature,X.T@(p-y)+penalty@weights)
        weights-=step
        if np.max(np.abs(step))<1e-6:break
    return sigmoid(design(queries)@weights)

def profile(observations, recent, home, against):
    def average(rows,key):
        values=[int(m[key]) for m in rows if m.get(key) not in ('',None)]
        return sum(values)/max(len(values),1)
    pos=observations[-1].get('position','').split('-')[0]
    return [home, len(recent)/5, len(observations), (sum(against[-5:])+4)/(len(against[-5:])+3),
            pos in ('G','GK'),pos in ('CD','LB','RB','CB','D','SW'),pos in ('F','FW','CF','LF','RF','ST','LW','RW'),
            *[average(seq,stat) for seq in (observations,recent)
              for stat in ('goals','shots','sot','starter','minutes')]]

def make_cards(game,now,hist,prior,shirt,conceded,targets,labels):
    teams=(game['local'],game['visita'])
    old=defaultdict(list)
    for club,name,metrics,*_ in game.get('players',[]):
        old[club,name].append(metrics)
    cards=[]
    for i,team in enumerate(teams):
        prev=hist[team][-5:] if not game.get('sinPrevia') else []
        ids=set().union(*(r.keys() for r in prev))
        latest={pid:prior[team,pid][-1]['name'] for pid in ids}
        unique=Counter(latest.values())
        seen=now[i]
        for pid in sorted(ids|set(seen)):
            past=[r[pid] for r in prev if pid in r]
            result=seen.get(pid)
            def actual(k):
                return int(result[k]) if result and result.get(k) not in ('',None) else None
            name=latest.get(pid) or result['name']
            no,day=shirt.get((team,pid),(None,None))
            card=dict(club=i,name=name,before=bool(past),played=result is not None,
                      shirt=no,shirtDate=day,matchShirt=result.get('jersey') if result else None,
                      own=actual('own_goals'),starter=result.get('starter')=='1' if result else None,
                      actualName=result['name'] if result and result['name']!=name else None,stats=[])
            saved=old[team,name]
            for j,field in enumerate(FIELDS):
                row=[None,actual(field),None,None,None]
                if past and j<6 and len(saved)==1 and unique[name]==1:
                    stored=saved[0][j]
                    row[:len(stored)]=stored
                    row[1]=actual(field)
                elif past:
                    values=[int(m[field]) for m in past if m.get(field) not in ('',None)]
                    if values:
                        row[0]=round(sum(values)/len(values),3)
                        row[2]=row[0]
                card['stats'].append(row)
            if past:
                x=profile(prior[team,pid],past,i==0,conceded[teams[1-i]])
                targets[game['fecha']].append((x,card))
                if actual('goals') is not None:
                    labels.append((game['fecha'],x,int(actual('goals')>0)))
            cards.append(card)
    return cards

def enrich(a,data):
    reports=actas.index(a.CACHE)
    by_league=defaultdict(list)
    for g in data['historial']+data['games']:
        by_league[g['liga']].append(g)
    labels=[];targets=defaultdict(list)
    counts=Counter()
    for folder,league in a.FOLDERS.items():
        played=defaultdict(lambda:[{},{}])
        for r in a.read(folder,'players'):
            if not r.get('player_id') or r['side'] not in ('H','A'):continue
            played[a.identity(folder,r)][int(r['side']=='A')][r['player_id']]=r
        hist=defaultdict(list);prior=defaultdict(list);shirt={};conceded=defaultdict(list)
        from itertools import groupby
        for day,fixtures in groupby(sorted(by_league[league],key=a.matchkey),key=lambda g:g['fecha']):
            completed=[]
            for g in fixtures:
                k=a.matchkey(g)[1:]
                record=reports.get(actas.key(folder,k),{})
                if g.get('real'):
                    g['acta']={n:v for n,v in record.items() if n!='players'}
                    if k in actas.FIXES and folder.startswith('GER_'):
                        g['acta']['correction']=actas.FIXES[k][2]
                now=played[k] if g.get('real') else [{},{}]
                cards=make_cards(g,now,hist,prior,shirt,conceded,targets,labels)
                g['fichas']=cards
                g['full']=bool(cards)
                counts['partidos_con_fichas']+=bool(cards)
                if g.get('real'):
                    if all(c['own'] is not None for c in cards if c['played']):
                        g['autogoles']=[sum(c['own'] for c in cards if c['played'] and c['club']!=i) for i in range(2)]
                    counts['actuaciones']+=sum(c['played'] for c in cards)
                    counts['dorsales_del_partido']+=sum(bool(c['matchShirt']) for c in cards)
                    counts['sin_pronostico_previo']+=sum(c['played'] and not c['before'] for c in cards)
                    completed.append((g,now))
            for g,now in completed:
                for i,team in enumerate((g['local'],g['visita'])):
                    hist[team].append(now[i])
                    conceded[team].append(g['real'][1-i][0])
                    for pid,r in now[i].items():
                        prior[team,pid].append(r)
                        if r.get('jersey'):shirt[team,pid]=(r['jersey'],day)
    if labels:
        dates,xs,ys=map(np.asarray,zip(*labels))
        brier=0.;ref=0.
        # Bloques de siete días. Se ajusta exclusivamente con días anteriores al bloque.
        batches=defaultdict(list)
        for day,rows in targets.items():
            d=a.date.fromisoformat(day)
            batches[min(d-a.timedelta(days=d.weekday()),a.TODAY+a.timedelta(days=1))].extend(rows)
        for start,rows in sorted(batches.items()):
            mask=dates<str(start)
            if mask.sum()<100:continue
            prob=fit_goals(xs[mask],ys[mask],[x for x,c in rows])
            for (_,card),p in zip(rows,prob):
                row=card['stats'][6]
                row[4]=round(float(p),5)
                # Media de goles compatible con P(>=1), con enlace Poisson.
                row[0]=round(float(-np.log1p(-p)),4)
                counts['estimaciones']+=1
                if row[1] is not None:
                    brier+=(p-int(row[1]>0))**2
                    ref+=(ys[mask].mean()-int(row[1]>0))**2
                    counts['evaluadas']+=1
        n=max(counts['evaluadas'],1)
        counts.update({'brier':round(brier/n,5),'referencia':round(ref/n,5)})
    data['cobertura_fichas']=dict(counts)
    return data['cobertura_fichas']
