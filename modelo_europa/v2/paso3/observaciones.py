"""Señales por partido de fuentes locales congeladas. Se conserva la fecha de cada revisión."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import sys, json, hashlib
from datetime import date
import numpy as np

ROOT=Path(__file__).resolve().parent
P2=ROOT.parent/'paso2'
sys.path.insert(0,str(P2))
from datos import inv, a, SNAP, FREEZE, FINAL, name, normalize, matches
from nucleo import features

OUT=ROOT/'resultados'
SIGNALS=('xg','puerta')
LEAGUES={league:f for f,league in a.FOLDERS.items()}

def read(path):
    return json.loads(path.read_bytes())

def write(filename,data):
    OUT.mkdir(exist_ok=True)
    (OUT/filename).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')

def integrity():
    tracked=read(P2/'proteccion.json')
    for f in P2.rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts:
            tracked[str(f.relative_to(P2))]=hashlib.sha256(f.read_bytes()).hexdigest()
    for f,digest in tracked.items():
        assert hashlib.sha256((P2/f).read_bytes()).hexdigest()==digest,f
    return tracked

@dataclass(frozen=True)
class Observation:
    values:tuple
    asof:str   # La primera fecha admisible del pronóstico es posterior a asof.
    source:str
    dated:bool

def historical():
    data={}
    for (code,y),rows in inv.xg_history().items():
        if y==2026: continue
        for (day,h,v),r in rows.items():
            def alias(n):
                if code=='DEN' and n=='Vejle':return normalize(code,'Vejle BK')
                return normalize(code,name(code,n))
            key=code,day,alias(h),alias(v)
            assert key not in data
            data[key]=r
    return data

def valid_shots(values,totals):
    return (inv.pair(values,True) and inv.pair(totals,True)
            and all(float(h)<=float(t) for h,t in zip(values,totals)))

def collect(ms):
    hist=historical()
    extra=read(a.CACHE/'complemento_ligas.json')['xg']
    ctx=read(a.CACHE/'contexto.json')['matches']
    raw=defaultdict(set)
    for f in a.FOLDERS:
        for r in a.read(f,'results'):
            shots=(r['home_target'],r['away_target'])
            if valid_shots(shots,[r['home_shots'],r['away_shots']]):
                raw[f,a.identity(f,r)].add(tuple(map(int,shots)))
    series={s:{} for s in SIGNALS}
    rejected=Counter()
    for i,m in enumerate(ms):
        if m.score is None:continue
        f=LEAGUES[m.league]
        c=f[:3]
        if m.season<2026:
            r=hist.get((c,m.day,*m.clubs))
            if not r:continue
            score=[r['home_score'],r['away_score']]
            if not inv.pair(score,True) or tuple(map(float,score))!=m.score:
                rejected['marcador_distinto_historial']+=1
                continue
            xg=(r['xg_home'],r['xg_away'])
            if inv.pair(xg):
                series['xg'][i]=Observation(tuple(map(float,xg)),m.day,'XG Mind',False)
            shots=(r['shots_on_target_home'],r['shots_on_target_away'])
            if valid_shots(shots,[r['shots_total_home'],r['shots_total_away']]):
                series['puerta'][i]=Observation(tuple(map(float,shots)),m.day,'XG Mind',False)
            continue
        key=(m.day,m.panel['local'],m.panel['visita'])
        shots=tuple(r[2] for r in m.panel['real'])
        if raw[f,key]=={shots} and valid_shots(shots,[r[1] for r in m.panel['real']]):
            series['puerta'][i]=Observation(shots,m.day,'Open Matchday',False)
        else:rejected['sin_confirmacion_remates']+=1
        k='|'.join(key)
        xm=extra.get(c,{}).get(k)
        item=ctx.get(f,{}).get(k,{})
        candidates=[]
        if (xm and inv.pair(xm['xg']) and tuple(xm['goals'])==m.score
                and m.day<xm['day']<=FREEZE):
            candidates.append(Observation(tuple(xm['xg']),xm['day'],'XG Mind',True))
        if item.get('source')=='11footy' and inv.pair(item.get('xg')) and m.day<='2026-11-10':
            candidates.append(Observation(tuple(item['xg']),'2026-11-10','11footy',True))
        # Conservar la primera versión que se pueda acreditar, sin sustituirla por revisiones futuras.
        if candidates:series['xg'][i]=min(candidates,key=lambda c:c.asof)
    return series,dict(rejected)

def coverage(ms,series):
    rows=[]
    for season in range(2023,2027):
        for league in LEAGUES:
            ix=[i for i,m in enumerate(ms) if m.season==season and m.league==league and m.score is not None]
            row=dict(temporada=season,liga=league,partidos=len(ix))
            for k,observations in series.items():
                row[k]=sum(i in observations for i in ix)
                row[k+'_con_fecha']=sum(i in observations and observations[i].dated for i in ix)
            rows.append(row)
    return rows

if __name__=='__main__':
    ms=matches()
    s,r=collect(ms)
    for k,v in s.items():
        print(k,len(v),Counter((ms[i].season,x.source) for i,x in v.items()))
    print(r)
    print('Integridad',len(integrity()))
