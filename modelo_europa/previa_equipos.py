"""Fuentes previas: titulares separados de actuaciones y cruces en los últimos 365 días."""
from collections import Counter,defaultdict
from datetime import date, timedelta
import numpy as np
import actual as a
import copas
from estilo import role
import previa_fuentes as pf

def record(history,day,home,away,h,v,competition,names=None,week=0):
    for i,(club,rival,scored,allowed) in enumerate(((home,away,h,v),(away,home,v,h))):
        if not club.startswith('@'):
            history[club].append((day,rival,int(scored),int(allowed),1-2*i,competition,
                                  names[1-i] if names else rival,week))

def history_of(games,archive,cups):
    history=defaultdict(list)
    for day,h,v,x,y,k,labels in archive:record(history,day,h,v,x,y,k,labels)
    for g in games:
        if g['real']:
            record(history,g['fecha'],g['local'],g['visita'],g['real'][0][0],g['real'][1][0],g['liga'],week=g['jornada'])
    done=set()
    for club,rows in cups.items():
        for day,tournament,other,stats in rows:
            key=(day,tournament,*sorted((club,other)))
            if key in done:continue
            done.add(key)
            # La tabla de copas ya está orientada desde el punto de vista del equipo.
            for team,rival,h,v in ((club,other,stats[0,0],stats[1,0]),(other,club,stats[1,0],stats[0,0])):
                if team in cups:history[team].append((day,rival,int(h),int(v),0,copas.CUPS[tournament],rival,0))
    return history

def reference(g,history):
    end=g['fecha']
    start=str(date.fromisoformat(end)-timedelta(days=365))
    def recent(team):
        return [r for r in history.get(team,[]) if start<=r[0]<end and (r[5]!=g['liga'] or r[7]<g['jornada'])]
    def weight(r):
        gap=(date.fromisoformat(end)-date.fromisoformat(r[0])).days
        return .5**(gap/135)
    def edge(r):
        # Un empate no equivale a una victoria. Descontar parte de la ventaja local.
        return float(np.tanh((r[2]-r[3]-.22*r[4])/1.6))
    h,v=g['local'],g['visita']
    home,away=recent(h),recent(v)
    pair=sorted([r for r in home if r[1]==v],reverse=True)
    if pair:
        raw=sum(weight(r)*edge(r) for r in pair)/(1.+sum(weight(r) for r in pair))
        display=[dict(fecha=r[0],local=r[2],visita=r[3],sede=r[4]) for r in pair]
        return dict(tipo='directo',n=len(pair),casos=display,ventaja=round(raw,6))
    def group(rows):
        table=defaultdict(list)
        for r in rows:table[r[1]].append(r)
        return table
    hh,vv=group(home),group(away)
    def mean(rows):
        return sum(weight(r)*edge(r) for r in rows)/sum(weight(r) for r in rows)
    def latest(rows):return max(rows,key=lambda r:r[0])
    pairs=[]
    for k in sorted(hh.keys()&vv.keys()):
        h1,v1=latest(hh[k]),latest(vv[k])
        w=(weight(h1)*weight(v1))**.5
        pairs.append((w,(mean(hh[k])-mean(vv[k]))/2,
                      dict(rival=h1[6],local=list(h1[2:4]),visita=list(v1[2:4]),fechas=[h1[0],v1[0]])))
    pairs.sort(key=lambda x:-x[0])
    raw=sum(w*y for w,y,_ in pairs)/(2.+sum(w for w,_,_ in pairs))
    return dict(tipo='comunes' if pairs else 'ninguno',n=len(pairs),
                casos=[d for _,_,d in pairs[:3]],ventaja=round(raw,6))

def squads():
    out=defaultdict(list)
    sheets={}
    for folder,l in a.FOLDERS.items():
        bygame=defaultdict(dict)
        for p in a.read(folder,'players'):
            if p.get('side') in ('H','A') and p.get('player_id'):
                bygame[a.identity(folder,p),p['side']][p['player_id']]=p
        for (key,side),people in bygame.items():
            team=key[1 if side=='H' else 2]
            xi={pid:p['name'] for pid,p in people.items() if p.get('starter')=='1'}
            # Para el encuentro objetivo se expone exclusivamente el identificador y nombre del titular.
            if len(xi)==11:sheets[(l,*key),team]=xi
            out[team].append((key,people))
    for team in out:out[team].sort(key=lambda item:item[0])
    return out,sheets

def profile(past,xi,source):
    appearances=Counter()
    minutes=Counter()
    roles={}
    rates=defaultdict(lambda:np.zeros(5))
    names={}
    groups=[]
    for i,players in enumerate(past[-12:][::-1]):
        starters=set()
        for pid,p in players.items():
            names[pid]=p['name']
            if p['starter']=='1':
                starters.add(pid)
                appearances[pid]+=.72**i
                roles.setdefault(pid,role(p['position']))
            if all(p.get(field) not in (None,'') for field in ['minutes','shots','sot','fouls_committed','goals','assists']):
                minutes[pid]+=float(p['minutes'])
                rates[pid]+=np.array([float(p[x]) for x in ('shots','sot','fouls_committed','goals','assists')])
        if len(starters)==11:groups.append(starters)
    order=sorted(appearances,key=lambda pid:(-appearances[pid],-minutes[pid],pid))
    keeper=[p for p in order if roles[p]==0]
    habitual=(keeper[:1]+[p for p in order if roles[p]!=0])[:11]
    if len(habitual)<11 and groups:habitual=sorted(groups[0])
    if not xi or len(xi)!=11:
        xi={pid:names[pid] for pid in habitual}
        source='probable'
    chosen=sorted(xi)
    priors=np.array([1.15,.4,1.13,.13,.095])
    def strength(ids):
        return sum(((rates[p]+4*priors)/(minutes[p]/90+4) for p in ids),np.zeros(5))
    scale=np.array([2.,1.,2.,.5,.4])
    current=strength(chosen)
    diff=(current-strength(habitual))/scale
    absolute=(current-11*priors)/scale
    lines=[sum(roles.get(p)==k for p in chosen)-sum(roles[p]==k for p in habitual) for k in (1,2,3)]
    change=len(set(chosen)-set(habitual))
    repeat=len(set(chosen)&groups[0]) if groups else None
    signal=np.clip(np.r_[diff,absolute,lines,change/3,(9-repeat)/3 if repeat!=None else 0],-2,2)
    if len(chosen)!=11 or len(habitual)!=11:signal*=0
    return signal,dict(origen=source,titulares=[xi[p] for p in chosen],cambios=change,repiten=repeat,
                       conHistorial=sum(minutes[p]>0 for p in chosen),partidos=len(past))

def inputs(data,online=False):
    games=data['games']+data['historial']
    raw,fixtures=pf.index(games)
    cups,_,_=copas.read_cups(a,games)
    history=history_of(games,raw,cups)
    roster,sheets=squads()
    rounds={a.matchkey(g)[1:]:g['jornada'] for g in games if g['real']}
    samples=[]
    for g in sorted(games,key=a.matchkey):
        if g.get('sinPrevia') or 'copas' not in g:continue
        k=a.matchkey(g)
        fx=fixtures.get((pf.TOUR[g['liga']],*k[1:]))
        saved=pf.lineup(fx,online and not g['real'])
        info=[]
        xx=[]
        for i,team in enumerate(k[2:]):
            past=[players for key,players in roster[team] if key[0]<g['fecha'] and key in rounds and rounds[key]<g['jornada']]
            xi=saved['starters'][i] if saved else sheets.get((k,team)) if g['real'] else None
            line,details=profile(past,xi,'captura' if saved else 'reconstruido')
            xx.append(line)
            info.append(details)
        feats=np.array(xx)
        x=np.concatenate([feats,feats[::-1]],axis=1)
        detail=dict(equipos=info,referencia=reference(g,history),captura=saved['when'] if saved else None,
                    inicio=fx['kick'] if fx else None)
        samples.append((g,x,detail))
    return sorted(samples,key=lambda r:r[0]['fecha'])
