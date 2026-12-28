"""Fuentes autorizadas. Inventario independiente de las métricas."""
import csv, re, os, json, hashlib, sys, unicodedata
from pathlib import Path
from collections import Counter,defaultdict
from datetime import date,datetime
from unittest.mock import patch
import numpy as np
from ..x1 import fuentes as f
from ..x1.desarrollo import datos as d
from ..x6 import cobertura as hu
from ..x62 import cobertura as last
from .. import registro as r
from .descarga import FILES

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['X13_ROOT'])
MOD=ROOT/'modelo_europa'
BASE=MOD/'v2/paso15'
PR=HERE/'privado'
TM=ROOT/'tmp/x12-dev/modelo_europa/v2/paso15/x12/privado'
LG=tuple(f.CODES)
TMC=dict(zip('GB1 ES1 IT1 L1 FR1 NL1 PO1 BE1 TR1 DK1'.split(),LG))
UE={'UEFA Champions League':'UCL','UEFA Europa League':'UEL','UEFA Europa Conference League':'UECL'}
F=hu.FIELDS[:11]
def ensure(x,msg):
    if not x:raise ValueError(msg)
def csvrows(path):
    with path.open(encoding='utf-8-sig',newline='') as fp:
        yield from csv.DictReader(fp)
def save(path,a):
    with path.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(a,fp,ensure_ascii=False,indent=2,allow_nan=False)
        fp.write('\n')
def dump(path,rows):
    with path.open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def read(p):
    return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def short(s):return f.norm(s)
def clean(s):
    s=short(s)
    s=re.sub(r'^(?:[0-9]+|afc|ac|sc|fc|as|rc|fk|sk|cf|cd|ud|us|ssd|vfb|vfl|sv|kv|sd|ss|ca|rcd|ogc|aj|stade)(?=.{5})','',s)
    return re.sub(r'(?:afc|ac|fc|cf|sc|fk|sk|calcio|sco|cfc|[0-9]+)$','',s)
def game(y,lg,day,h,a,z,kind='L',week=0):
    ensure(f'{y}-07-01'<=day<f'{y+1}-07-01' and h!=a,'Fecha o identidad')
    return dict(y=y,lg=lg,day=day,h=h,a=a,z=z,kind=kind,w=week)
def vals(x):
    return {k:tuple(map(float,x[:,i])) for i,k in enumerate(F) if np.isfinite(x[:,i]).all()}
def calendar_map(left,right):
    def signatures(keys):
        m=defaultdict(set)
        for dt,h,a in keys:
            m[h].add((dt,0))
            m[a].add((dt,1))
        return m
    dst=signatures(right)
    out={}
    for t,days in signatures(left).items():
        scored=sorted(((len(days&s),k) for k,s in dst.items()),reverse=True)
        if len(scored)>1 and scored[0][0]>=10 and scored[0][0]-scored[1][0]>=4:
            out[t]=scored[0][1]
    ensure(len(set(out.values()))==len(out),'Alias ambiguo')
    return out

def leagues():
    out=[]
    with patch.object(hu,'DB',BASE/'historico_unificado/privado/historial.sqlite'):
        rows=hu.data([2023,2024])
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        ensure(a['id']==b['id'] and a['club']==b['rival'],'Pareja HU')
        if a['tipo']=='liga':
            z={k:(a[k],b[k]) for k in F if a[k]!=None and b[k]!=None}
            out.append(game(a['temporada'],a['competicion'],a['fecha'],a['club'],b['club'],z))
    with patch.multiple(f,DATA=MOD/'datos',MOD=MOD,V=MOD/'v2'):
        for lg,rows in last.history().items():
            for _,_,(a,b),v,_,day in rows:out.append(game(2025,lg,day,a,b,vals(v)))
    tm=defaultdict(list)
    labels={row['club_id']:row['name'] for row in csvrows(TM/'clubs.csv')}
    for row in csvrows(TM/'games.csv'):
        if row['season'] not in ('2021','2022','2023','2024','2025'):continue
        lg=TMC.get(row['competition_id'])
        if lg and row['home_club_goals'].isdigit() and row['away_club_goals'].isdigit():
            tm[int(row['season']),lg].append((row['date'],row['home_club_id'],row['away_club_id'],
                   (int(row['home_club_goals']),int(row['away_club_goals']))))
    mapping={}
    for y in range(2023,2026):
        for lg in LG:
            match=calendar_map([v[:3] for v in tm[y,lg]],[(v['day'],v['h'],v['a']) for v in out if v['lg']==lg and v['y']==y])
            for t,c in match.items():
                if (lg,t) in mapping:ensure(c==mapping[lg,t],'Identidad TM incompatible')
                mapping[lg,t]=c
    for y in (2021,2022):
        for lg in LG:
            for day,h,a,score in tm[y,lg]:
                ids=[mapping.setdefault((lg,t),lg+'/'+short(labels[t])) for t in (h,a)]
                out.append(game(y,lg,day,*ids,dict(goles=score)))
    return out,{c:labels[t] for (lg,t),c in mapping.items()}

def roster(games):
    m=defaultdict(set)
    for g in games:
        if g['kind']=='L':m[g['y'],g['lg']].update((g['h'],g['a']))
    return m

def parse(file,year):
    text=file.read_text(encoding='utf-8-sig')
    count=int(re.search(r'# Matches\s+(\d+)',text)[1])
    day=None
    out=[]
    for ln in text.splitlines():
        ln=ln.strip()
        m=re.match(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(\w{3})\s+(\d+)',ln)
        if m:
            mon='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(m[2])+1
            dt=date(year+int(mon<7),mon,int(m[3]))
            ensure('Mon Tue Wed Thu Fri Sat Sun'.split()[dt.weekday()]==m[1],'Día incorrecto')
            day=str(dt)
            continue
        if not day or not ln or ln[0] in '#▪=':continue
        ln=re.sub(r'^\d\d?:\d\d\s+','',ln)
        if ' v ' in ln:
            h,other=ln.split(' v ',1)
            m=re.match(r'(.+?)\s+(\d+-\d+.*)$',other.strip())
            if not m:continue
            a,score=m.groups()
        else:
            m=re.match(r'(.+?)\s+(\d+-\d+.*?)(?:\s{2,})(\S.*)$',ln)
            if not m:continue
            h,score,a=m.groups()
        z={}
        if not re.search(r'a\.e\.t|pen\.|awd|abandon|annul|w/o',score,re.I):
            z['goles']=tuple(map(int,re.match(r'(\d+)-(\d+)',score).groups()))
        out.append((day,h.strip(),a.strip(),z))
    ensure(len(out)<=count,'Calendario sobredimensionado')
    return out,count

def xgm(games):
    leagues,aliases=f.mappings()
    start=defaultdict(list)
    for row in csvrows(MOD/'v2/fuentes/xgmind.csv'):
        if row['season_year'] not in ('2021','2022','2023','2024','2025'):continue
        lg=UE.get(row['league']) or leagues.get((row['country'],row['league']))
        if row['league']=='Championship' and row['country']=='England':lg='ENG2'
        if row['country']!='Brazil':
            lg={'2. Bundesliga':'GER2','Serie B':'ITA2','Eerste Divisie':'NED2','Segunda División':'ESP2',
                'Challenger Pro League':'BEL2','FA Cup':'ENG_FA','League Cup':'ENG_EFL','Copa del Rey':'ESP_REY',
                'KNVB Beker':'NED_NL'}.get(row['league'],lg)
        if lg not in LG+tuple(FILES):continue
        start[int(row['season_year']),lg].append(row)
    known=defaultdict(dict)
    for g in games:known[g['y'],g['lg']][g['day'],g['h'],g['a']]=g
    for k,rows in start.items():
        idx=known[k]
        if not idx:continue
        m=calendar_map([(a['match_date'],a['home_team'],a['away_team']) for a in rows],idx)
        if k[1] in FILES:
            teams={t for dt,h,b in idx for t in (h,b)}
            for name in {a[s+'_team'] for a in rows for s in ('home','away')}:
                if name in m:continue
                choices=[t for t in teams if {clean(name),short(name),short(aliases.get(t[:3],{}).get(name,name))} &
                         {short(t.split('/')[-1]),clean(t.split('/')[-1])}]
                if len(choices)==1:m[name]=choices[0]
        for a in rows:
            day=a['match_date']
            h,b=[m.get(a[s+'_team']) for s in ('home','away')]
            g=idx.get((day,h,b))
            if not g:continue
            z=g['z']
            if z.get('goles')!=tuple(float(a[s+'_score']) for s in ('home','away')):continue
            for field,key in [('remates','shots_total'),('arco','shots_on_target'),('corners','corners'),('posesion','possession')]:
                pair=[a[key+'_'+s] for s in ('home','away')]
                if field in z:continue
                if f.fraction(*pair) if field=='posesion' else (all(t and re.fullmatch(r'\d+(?:\.0+)?',t) for t in pair) and f.countable(list(map(float,pair)))):
                    z[field]=tuple(map(float,pair))

def keys(g):return (g['day'],g['lg'],g['w'],g['h'],g['a'])
def load26():
    with patch.object(hu,'DB',BASE/'historico_unificado/privado/historial.sqlite'):
        rows=hu.data([2026])
    out=[]
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        ensure(a['id']==b['id'],'Pareja incompleta')
        z={k:(a[k],b[k]) for k in F if a[k]!=None and b[k]!=None}
        typ={'liga':'L','copa':'C','uefa':'U'}[a['tipo']]
        out.append(game(2026,a['competicion'],a['fecha'],a['club'],b['club'],z,typ,a['jornada'] or 0))
    return out

def cup_alias():
    # Equivalencias preexistentes del proyecto para calendarios OpenFootball.
    import ast
    tree=ast.parse((BASE/'historico_unificado/base.py').read_text(encoding='utf8'))
    pairs=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='MANUAL')
    return {lg:dict(zip(a.split('|'),b.split('|'),strict=True))|d.LOOKUP[lg] for lg,(a,b) in pairs.items()}

def extra(games,names):
    by=roster(games)
    lookup=cup_alias()
    index=defaultdict(set)
    for (y,lg),clubs in by.items():
        for club in clubs:
            for z in (club.split('/')[-1],names.get(club,'')):
                for form in (short(z),clean(z)):
                    if len(form)>2:index[y,lg,form].add(club)
    def identify(y,lg,label,kind):
        if lg=='MCO':lg='FRA'
        known=lookup.get(lg,{}).get(label,label)
        key=last.club(lg,known) if lg in LG else ''
        key={'SBV Excelsior':'NED/excelsiorrotterdam','Odense BK':'DEN/odenseboldklub',
             'Coventry City FC':'ENG/coventry','Hull City AFC':'ENG/hull',
             'Racing Santander':'ESP/rracingclub','Deportivo La Coruña':'ESP/rcdeportivo'}.get(label,key)
        if key in by[y,lg]:return key
        for form in (short(label),clean(label),clean(known)):
            if len(index[y,lg,form])==1:return next(iter(index[y,lg,form]))
        return 'ext/'+lg+'/'+short(label)
    meta={}
    seen=set()
    aliases={}
    for p in sorted((PR/'of').glob('*.txt')):
        year,c=p.stem.split('_',1)
        year=int(year)
        kind='U' if c in UE.values() else 'D' if c.endswith('2') else 'C'
        lg=c[:3]
        rows,n=parse(p,year)
        meta[year,c]=n
        for day,h,a,z in rows:
            ids=[]
            for label in (h,a):
                if kind=='U':
                    m=re.fullmatch(r'(.+) \(([A-Z]{3})\)',label)
                    if not m:break
                    label,lg=m.groups()
                candidate=identify(year+int(kind=='D'),lg,label,kind)
                ids.append(candidate)
            if len(ids)<2:continue
            t=(day,c,*ids)
            ensure(t not in seen,'Encuentro duplicado')
            seen.add(t)
            games.append(game(year,c,day,*ids,z,kind))
    return meta

def inventory():
    games,names=leagues()
    games.extend(load26())
    meta=extra(games,names)
    xgm([g for g in games if g['y']<=2025])
    games.sort(key=keys)
    by=roster(games)
    lines=[]
    for year in range(2021,2026):
        for c in [*LG,*FILES]:
            group=[g for g in games if g['y']==year and g['lg']==c]
            kind='L' if c in LG else 'U' if c in UE.values() else 'D' if c.endswith('2') else 'C'
            records=group
            asc=''
            if kind=='D':
                lg=c[:3]
                promoted=by[year+1,lg]-by[year,lg]
                records=[g for g in group if {g['h'],g['a']}&promoted]
                asc=len({t for g in records for t in (g['h'],g['a']) if t in promoted})
            lines.append(dict(inicio=year,tipo=kind,torneo=c,anunciados_OF=meta.get((year,c),''),
                         partidos_fuente=len(group) if group else 'ND',ascendidos_vinculados=asc if group else '',
                         partidos=len(records) if group else 'ND',
                         **{k:sum(k in g['z'] for g in records) if group else 'ND' for k in F}))
    dump(HERE/'cobertura.csv',lines)
    ensure(len({keys(g) for g in games})==len(games),'Identidad repetida')
    for year in range(2021,2027):
        group=[g for g in games if g['y']==year]
        p=PR/f'{year}.json'
        if p.exists():ensure(read(p)==json.loads(json.dumps(group)),'Inventario distinto. Usar un directorio nuevo')
        else:save(p,group)
        print(year,Counter(g['kind'] for g in group),Counter(k for g in group if g['kind']=='L' for k in g['z']))
    print('D',[(a['inicio'],a['torneo'],a['ascendidos_vinculados']) for a in lines if a['tipo']=='D' and a['partidos']!='ND'])

if __name__=='__main__':inventory()
