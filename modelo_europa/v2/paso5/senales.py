"""Variables retrospectivas. No se consulta el acta del encuentro objetivo."""
from pathlib import Path
import sys, csv, hashlib, json, math
from datetime import date
from collections import defaultdict,Counter
import numpy as np

ROOT=Path(__file__).resolve().parent
P4=ROOT.parent/'paso4'
sys.path.insert(0,str(P4))
from perfiles import (frozen, P3, P2, FINAL, FREEZE, SNAP, read, matches, collect, historical, LEAGUES,
                      a, inv, possessions, features, blocks, BASE)
from combinacion import windows
from nucleo import fit, predict, units, FOLDS, nll, NAMES, output, poisson
import evaluar as ev
OUT=ROOT/'resultados'
LABELS={'BT':'V2 de referencia','Q':'Calidad','P':'Presión ofensiva','T':'Contraste táctico'}
MARKETS=['Goles','Remates','Remates a puerta','Córners','Faltas','Amarillas','Rojas','Fueras de juego','Remates bloqueados','Paradas']
EXTRA={'BT':[], 'Q':['xg_por_tiro','xg_por_tiro_permitido_rival'],
       'P':['tiros_favor','tiros_permitidos_rival','corners_favor','corners_permitidos_rival'],
       'T':['diferencia_posesion','diferencia_precision_pase','verticalidad_ante_posesion_rival',
            'atacantes_contra_centrales','diferencia_amplitud','diferencia_poblamiento_medio']}

def safeguard():
    h=frozen()
    assert h==read(P4/'resultados/integridad.json')
    for p in P4.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            h[str(p.relative_to(P4.parent))]=hashlib.sha256(p.read_bytes()).hexdigest()
    return h

def write(path,x):
    OUT.mkdir(exist_ok=True)
    (OUT/path).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')

def table(path,rows):
    cols=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/path).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=cols,delimiter=';')
        w.writeheader()
        w.writerows(rows)

def lineup(roles):
    if len(roles)!=11 or roles.count('G')!=1:return (None,)*4
    center=sum(v in ('CD','CD-L','CD-R','SW') for v in roles)
    front=sum(v in ('F','LF','RF','CF-L','CF-R','RCF','AM','AM-L','AM-R') for v in roles)
    wide=sum(v in ('LB','RB','LM','RM','LF','RF','AM-L','AM-R') for v in roles)
    mid=sum(v in ('DM','M','CM','CM-L','CM-R','LM','RM','AM') for v in roles)
    return center,front,wide,mid

def inputs(ms):
    history=historical()
    series,_=collect(ms)
    raw=defaultdict(set)
    roles=defaultdict(dict)
    for f in a.FOLDERS:
        for r in a.read(f,'results'):
            if inv.pair((r['home_target'],r['away_target']),True):
                raw[f,a.identity(f,r)].add(tuple(r.get(s+'_'+c) for c in
                    ('shots','target','possession','passes','passes_acc','big_chances','box_shots')
                    for s in ('home','away')))
        for p in a.read(f,'players'):
            if p['starter']=='1' and p.get('player_id'):
                roles[f,a.identity(f,p),p['side']][p['player_id']]=p['position']
    actions={}
    summary=defaultdict(Counter)
    for i,m in enumerate(ms):
        if m.score is None:continue
        s=summary[m.season,m.league]
        s['partidos']+=1
        f=LEAGUES[m.league]
        if m.panel:
            k=m.day,m.panel['local'],m.panel['visita']
            assert len(raw[f,k])==1
            vals=next(iter(raw[f,k]))
            t=tuple(map(float,vals[:2]))
            assert t==tuple(p[1] for p in m.panel['real'])
            assert tuple(map(float,vals[2:4]))==tuple(p[2] for p in m.panel['real'])
            corners=tuple(float(p[3]) for p in m.panel['real'])
            pos=possessions(vals[4:6])
            acc=[None,None];vertical=[None,None]
            for w in (0,1):
                if inv.pair([vals[6+w],vals[8+w]]):
                    passes,good=float(vals[6+w]),float(vals[8+w])
                    if 0<=good<=passes and passes>0:
                        acc[w]=good/passes
                        vertical[w]=100*t[w]/passes
            form=[lineup(list(roles[f,k,side].values())) for side in ('H','A')]
            s['ocasiones_grandes']+=int(inv.pair(vals[10:12]))
            s['once_roles']+=int(all(row[0] is not None for row in form))
            s['pases']+=int(all(p is not None for p in acc))
        else:
            row=history.get((f[:3],m.day,*m.clubs))
            if not row or not inv.pair([row['home_score'],row['away_score']],True) or (
                    float(row['home_score']),float(row['away_score']))!=m.score:continue
            def pair(k):
                p=[row[k+'_'+w] for w in ('home','away')]
                return tuple(map(float,p)) if inv.pair(p,True) else (None,None)
            t=pair('shots_total')
            corners=pair('corners')
            pos=possessions((row['possession_home'],row['possession_away']))
            acc=vertical=[None,None]
            form=[(None,)*4]*2
        xg=series['xg'].get(i)
        actions[i]=[dict(shots=t[w],corners=corners[w],pos=pos[w],acc=acc[w],vert=vertical[w],
             center=form[w][0],front=form[w][1],wide=form[w][2],mid=form[w][3],
             xg=xg.values[w] if xg else None,stamp=xg.asof if xg else None) for w in (0,1)]
        s['calidad']+=int(xg is not None and all(v is not None and v>0 for v in t))
        s['presion']+=int(None not in t and None not in corners)
        s['posesion']+=int(None not in pos)
    return actions,series,[dict(temporada=y,liga=l,**d) for (y,l),d in sorted(summary.items())]

def historical_signals(ms,actions):
    day=[date.fromisoformat(m.day).toordinal() for m in ms]
    memory=defaultdict(list)
    signals={k:np.full((len(ms),2,len(names)),np.nan) for k,names in EXTRA.items()}
    audits={}
    for i,m in enumerate(ms):
        profiles=[]
        audits[i]=[]
        for w,club in enumerate(m.clubs):
            h=[(j,u) for j,u in memory[m.league,club] if 0<day[i]-day[j]<=540 and
                  (m.season!=ms[j].season or not m.week or ms[j].week<m.week)]
            def tail(valid,n):
                for rank,(j,u) in enumerate(reversed(valid[-n:])):
                    yield j,u,2**(-rank/(n/2)-(day[i]-day[j])/240)
            def rate(k,vs=False,n=15):
                valid=[(j,u) for j,u in h if actions[j][u^vs][k] is not None]
                total=weight=0.
                for j,u,z in tail(valid,n):
                    total+=actions[j][u^vs][k]*z
                    weight+=z
                return total/weight if weight else np.nan
            def quality(vs):
                valid=[(j,u) for j,u in h if actions[j][u^vs]['xg'] is not None
                     and actions[j][u^vs]['stamp']<m.day and (actions[j][u^vs]['shots'] or 0)>0]
                num=den=0.
                for j,u,z in tail(valid,20):
                    item=actions[j][u^vs]
                    num+=z*item['xg']
                    den+=z*item['shots']
                # Suavizado de la calidad de las ocasiones. Si no hay muestra, la variable queda ausente.
                return ((num+3.15)/(den+30) if den else np.nan),len(valid)
            qf,nq=quality(False)
            qa,na=quality(True)
            signals['Q'][i,w,0]=qf
            signals['Q'][i,1-w,1]=qa
            for n,k in enumerate(('shots','corners')):
                signals['P'][i,w,2*n]=rate(k)
                signals['P'][i,1-w,2*n+1]=rate(k,True)
            profiles.append({k:rate(k,False,10) for k in ('pos','acc','vert','center','front','wide','mid')})
            audits[i].append(dict(ultima_fecha=ms[h[-1][0]].day if h else None,calidad=min(nq,na,20),
                presion=min(sum(1 for j,u in h if actions[j][u]['shots'] is not None and actions[j][u]['corners'] is not None),15),
                tactica=min(sum(1 for j,u in h if actions[j][u]['center'] is not None and actions[j][u]['acc'] is not None),10)))
        for w in (0,1):
            u,v=profiles[w],profiles[1-w]
            signals['T'][i,w]=[u['pos']-v['pos'],u['acc']-v['acc'],(u['vert']-3.)*(v['pos']-.5),
                               u['front']-v['center'],u['wide']-v['wide'],u['mid']-v['mid']]
        if i in actions:
            assert m.score is not None
            for w,c in enumerate(m.clubs):memory[m.league,c].append((i,w))
    return signals,audits

def prepare(ms):
    actions,series,source=inputs(ms)
    extra,audit=historical_signals(ms,actions)
    x,prior=features(ms,BASE[0])
    variants,_=blocks(ms,x,series['puerta'],'puerta')
    return x[:,:,:5],prior,variants,extra,audit,source

if __name__=='__main__':
    xs=matches()
    act,ss,coverage=inputs(xs)
    print({k:sum(c.get(k,0) for c in coverage if c['temporada']==2026) for k in coverage[-1] if k not in ('liga','temporada')})
    print('Protegidos',len(safeguard()))
