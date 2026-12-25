"""Copia al 22/12/2026. Solo lectura. Fechas UTC por día de juego."""
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import json, re, sys, unicodedata
import numpy as np

HERE=Path(__file__).resolve().parent
V2=HERE.parent
ARCH=V2.parents[1]/'informes/revision_j2/copia/modelo_europa'
sys.path.insert(0,str(ARCH))
sys.path.insert(0,str(V2))
import actual as a
import inventario as inv
from fuentes_recientes import name

assert Path(a.__file__).resolve().parent==ARCH, 'Se requiere la copia aislada'
a.CACHE=ARCH/'datos/openmatchday_2627'
SNAP=ARCH/'salida/temporada_2627.json'
FREEZE='2026-12-22'
START='2026-07-01'
FINAL='2026-12-01'
EXTRA={'Gaziantep FK':'Gaziantep','Aarhus GF':'AGF','Vejle BK':'Vejle Boldklub',
       'Odense BK':'Odense Boldklub','Lyngby BK':'Lyngby Boldklub',
       'SønderjyskE':'Sønderjyske Fodbold','Kasımpaşa SK':'Kasimpasa'}


def normalize(code,club):
    club=EXTRA.get(club,club) if code in ('DEN','TUR') else club
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',club.lower().replace('ı','i')))


@dataclass
class Match:
    day:str
    league:str
    clubs:tuple
    score:tuple|None
    source:str
    week:int=0
    starters:tuple=(None,None)
    panel:dict=field(default_factory=dict)

    @property
    def season(self):
        return int(self.day[:4])-int(self.day[5:7]<'07')

    @property
    def key(self):
        return self.league,self.day,*self.clubs


def past(season,c):
    if season==2025:
        seen=set()
        for path in sorted((a.CACHE/'previa').glob(inv.TOUR[c]+'_??????.json')):
            for mid,kick,teams,score,names in inv.read(path)['rows']:
                if mid in seen or not ('2025-07'<=kick<'2026-07' and inv.pair(score,True)):continue
                seen.add(mid)
                yield kick[:10],names,score,'ESPN'
    else:
        day=None
        path=inv.PUBLIC/f'{season}-{(season+1)%100}_{inv.CODES[c]}.txt'
        for s in path.read_text(encoding='utf-8-sig').splitlines():
            s=s.strip()
            md=re.match(r'^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d+)',s)
            if md:
                month='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(md[1])+1
                day=date(season+int(month<7),month,int(md[2])).isoformat()
            m=re.search(r'^(?:\d\d?:\d\d\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s|$)',s)
            if m and day:yield day,(m[1].strip(),m[2].strip()),(int(m[3]),int(m[4])),'OpenFootball'


def matches():
    panel=inv.read(SNAP)
    assert panel['updated']==FREEZE
    current=panel['games']+panel['historial']
    db=inv.xg_history()
    rows=[]
    for f,league in a.FOLDERS.items():
        c=f[:3]
        for season in (2023,2024,2025):
            if c in ('DEN','TUR'):
                source=past(season,c)
            else:
                source=((k[0],[name(c,n) for n in k[1:]],(r['home_score'],r['away_score']),'XG Mind')
                        for k,r in db[c,season].items() if inv.pair((r['home_score'],r['away_score']),True))
            for day,teams,g,src in source:
                rows.append(Match(day,league,tuple(normalize(c,n) for n in teams),tuple(int(float(i)) for i in g),src))
        xi=defaultdict(set)
        for p in a.read(f,'players'):
            if p.get('starter')=='1' and p.get('player_id'):
                xi[a.identity(f,p),p['side']].add(p['player_id'])
        for g in current:
            if g['liga']!=league:continue
            key=(g['fecha'],g['local'],g['visita'])
            teams=tuple(normalize(c,n) for n in key[1:])
            goals=tuple(r[0] for r in g['real']) if g.get('real') else None
            starters=tuple(frozenset(xi[key,side]) if len(xi[key,side])==11 else None for side in 'HA')
            rows.append(Match(key[0],league,teams,goals,'Panel',g['jornada'],starters,g))
    rows.sort(key=lambda m:m.key[1:]+(m.league,))
    assert len(set(m.key for m in rows))==len(rows)
    assert all(m.clubs[0]!=m.clubs[1] and all(m.clubs) for m in rows)
    assert all(m.score is None or m.day<=FREEZE for m in rows)
    return rows


if __name__=='__main__':
    ms=matches()
    print(Counter((m.season,m.source) for m in ms if m.score))
    for l in a.FOLDERS.values():
        sets=[{n for m in ms if m.league==l and m.season==s and m.score for n in m.clubs} for s in range(2023,2027)]
        print(l,[len(s) for s in sets], [len(p&q) for p,q in zip(sets,sets[1:])])
