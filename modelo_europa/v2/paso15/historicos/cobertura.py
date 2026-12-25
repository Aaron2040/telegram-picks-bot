"""Auditoría de cobertura. Las cuotas de cierre quedan en un campo separado."""
import csv
from collections import Counter,defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import hashlib
import json
import math
import numpy as np
from descarga_fd import FD, CODES

LEAGUES=dict(zip(CODES+['DNK'],['Premier League','LaLiga','Serie A','Bundesliga','Ligue 1','Eredivisie','Primeira Liga','Bélgica','Süper Lig','Superliga']))
BKS=('B365','BW','IW','WH','VC','BF','1XB','BFD','BMGM','BV','CL','LB')
HERE=Path(__file__).resolve().parent
SEASONS=(2023,2024,2025)

def prices(row,closing=False):
    books={}
    for b in BKS:
        try: v=np.array([float(row[b+('C' if closing else '')+k]) for k in 'HDA'])
        except (ValueError,KeyError,TypeError):continue
        if np.isfinite(v).all() and (v>1).all():
            q=1/v
            books[b]=q/q.sum()
    return books

def consensus(books):
    if len(books)<2:return None
    p=np.median(np.array(list(books.values())),axis=0)
    return p/p.sum()

def read_csv(path):
    data=path.read_bytes()
    try:s=data.decode('utf-8-sig')
    except UnicodeDecodeError:s=data.decode('cp1252')
    yield from csv.DictReader(s.splitlines())

def parse(code,r):
    dk=code=='DNK'
    day=datetime.strptime(r['Date'],'%d/%m/%Y').date()
    season=day.year-int(day.month<7)
    assert season in SEASONS and (dk or r['Div']==code)
    teams=tuple(r[k].strip() for k in (('Home','Away') if dk else ('HomeTeam','AwayTeam')))
    assert all(teams) and teams[0]!=teams[1]
    goals=tuple(int(r[k]) for k in (('HG','AG') if dk else ('FTHG','FTAG')))
    sign=0 if goals[0]>goals[1] else 1 if goals[0]==goals[1] else 2
    assert min(goals)>=0 and r['Res' if dk else 'FTR']=='HDA'[sign]
    shots=None
    if all(r.get(x,'').strip() for x in ('HS','AS','HST','AST')):
        shots=((int(r['HS']),int(r['HST'])),(int(r['AS']),int(r['AST'])))
        if any(a<b or b<0 for a,b in shots):shots=None
    pre=prices(r)
    close=prices(r,True)
    return dict(league=LEAGUES[code],code=code,day=day.isoformat(),year=season,clubs=teams,score=goals,
                shots=shots,ref=bool(r.get('Referee','').strip()),sign=sign,
                pre=consensus(pre),close=consensus(close),pre1=bool(pre),
                close1=bool(close) or any(all(r.get(b+'C'+k) for k in 'HDA') for b in ('Avg','PS')),
                b365='B365' in pre,b365c='B365' in close)

def matches():
    rows=[]
    for y in SEASONS:
        for c in CODES:
            for r in read_csv(FD/f'{y%100}{y%100+1}'/(c+'.csv')):
                x=parse(c,r)
                assert x['year']==y
                rows.append(x)
    for r in read_csv(FD/'DNK.csv'):
        rows.append(parse('DNK',r))
    rows.sort(key=lambda x:(x['day'],x['code'],x['clubs']))
    assert len({(x['code'],x['day'],x['clubs']) for x in rows})==len(rows)
    return rows

def export(path,rows):
    if not rows:return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader()
        w.writerows(rows)

def audit():
    import sys
    sys.path.insert(0,str(HERE.parents[1]/'paso2'))
    import datos
    ms=[m for m in datos.matches() if m.season in SEASONS]
    src={m.key:m.score for m in ms}
    mapping=json.loads((HERE/'alias.json').read_text(encoding='utf8'))
    rows=matches()
    teams=[]
    table=[]
    counts={}
    for code,l in LEAGUES.items():
        ids={n for m in ms if m.league==l for n in m.clubs}
        sample=[x for x in rows if x['code']==code]
        names=sorted({n for x in sample for n in x['clubs']})
        namesmap={n:mapping[code].get(n,datos.normalize('',n)) for n in names}
        assert len(set(namesmap.values()))==len(namesmap)
        for n,k in namesmap.items():
            teams.append(dict(liga=l,football_data=n,proyecto=k if k in ids else '',estado='sin par' if k not in ids else 'alias' if n in mapping[code] else 'directo'))
        for k in sorted(ids-set(namesmap.values())):teams.append(dict(liga=l,football_data='',proyecto=k,estado='solo proyecto'))
        for x in sample:
            lookup=(l,x['day'],*(namesmap[n] for n in x['clubs']))
            x['same']=lookup in src
            x['different']=lookup in src and src[lookup]!=x['score']
        for y in (*SEASONS,0):
            a=[x for x in sample if not y or x['year']==y]
            summary=dict(liga=l,temporada=f'{y}/{(y+1)%100}' if y else 'Todas',partidos=len(a))
            summary.update({k:sum(bool(x[k]) if k not in ('pre','close') else x[k] is not None for x in a)
                      for k in ('shots','ref','pre1','pre','b365','close1','close','b365c','same','different')})
            table.append(summary)
    export(HERE/'cobertura.csv',table)
    export(HERE/'equipos.csv',teams)
    print('Diferencias sin resolver de nombres',[(x['liga'],x['football_data'],x['proyecto']) for x in teams if x['estado'] not in ('alias','directo')])
    print('Cruces',Counter(x['estado'] for x in teams))
    print('Cobertura en las tres temporadas:')
    print(*table[0])
    for x in table:
        if x['temporada']=='Todas': print(*x.values())
    revisions=[dict(liga=x['league'],dia=x['day'],local=x['clubs'][0],visita=x['clubs'][1],observacion='marcador distinto' if x['different'] else 'sin cruce de fecha y equipo')
               for x in rows if x['different'] or not x['same']]
    export(HERE/'revision.csv',revisions)
    print('Por revisar',len(revisions))
    print([(x['day'],x['clubs']) for x in rows if x['different']][:9])
    print('Cuotas y árbitros',len([x for x in rows if x['pre'] is not None]),len([x for x in rows if x['close1']]),len([x for x in rows if x['ref']]))
    print('Consenso y cierre',sum(x['pre'] is not None and x['close'] is not None for x in rows))

if __name__=='__main__':audit()
