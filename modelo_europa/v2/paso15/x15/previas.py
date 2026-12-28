"""X15. Lectura por columnas, decisiones puramente previas y control de ediciones."""
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
from math import isfinite, sqrt
from pathlib import Path
import csv, io, json, os, re, unicodedata

from .inventario import HERE, CODES, NAMES, columns
MARKETS=('1X2','OU25')
THRESHOLDS=(2,5,8)
VARIANTS=('avg_prop','avg_shin','cesta_prop','cesta_shin')
SEASONS=('2024/25','2025/26','2026/27')
LEAGUE=dict(zip(CODES,['Premier League','LaLiga','Serie A','Bundesliga','Ligue 1',
                       'Eredivisie','Primeira Liga','Bélgica','Süper Lig','Superliga']))
BASKETS={'2024/25':('B365','BF','BFE','BW','WH','1XB'),
         '2025/26':('B365','BFE','BW','BV','BFD','BMGM','CL','LB')}
PINNED={'v2/paso14/resultados/panel.json':'d5d3c0c4d168cfcb0738ddfbc8d4f43678bdd5097048be2820130ff7edb37811',
        'salida/temporada_2627.json':'b005e1cd445ab1ab78051fd01d5c9468f9d9f730d8821f0f399f6913dae1a34d',
        'v2/paso15/historicos/alias.json':'505be0c094d13770ec2da6e5bf6dc7f0c97b3bfcb19c1ffca2bf18adc80b6369',
        'v2/paso15/mercado_2627/clubes.json':'24061f00351867eba547797380e21d5f9a6c4297c8090fea7de551a33af582c5'}

def check(ok,why):
    if not ok:raise ValueError(why)

def hashed(data):
    return sha256(data).hexdigest()

def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()

def source_root():
    return Path(os.environ['FD_ROOT'])

def sources(year):
    rows=list(csv.DictReader((HERE/'fuentes.csv').open(encoding='utf-8-sig')))
    chosen=[r for r in rows if r['temporada']==year]
    check([r['codigo'] for r in chosen]==CODES,'Inventario incompleto')
    return chosen

def records(year,stage):
    # Las dos cifras del resultado y el signo solo se proyectan al liquidar.
    check(stage in ('pre','cierre','real'),'Vista inválida')
    close=stage=='cierre'
    for meta in sources(year):
        lg=meta['codigo']
        dk=lg=='DNK'
        root=source_root()
        if year==SEASONS[2]:
            folder=Path(os.environ.get('X15_SNAPSHOT',root/'tmp/x15-dev/modelo_europa/v2/paso15/x15/privado'))
        else:
            folder=root/'modelo_europa/datos/footballdata'
            if not dk: folder/=year[2:4]+year[-2:]
        raw=(folder/(lg+'.csv')).read_bytes()
        check(hashed(raw)==meta['sha256'],'Huella de fuente distinta '+lg+year)
        names=('Home','Away') if dk else ('HomeTeam','AwayTeam')
        if stage=='real':
            use=('HG','AG','Res') if dk else ('FTHG','FTAG','FTR')
        else:
            brands={'Avg','B365','Max',*BASKETS.get(year,())}
            use=sorted({k for b in brands for m in MARKETS for k in columns(b,m,close)})
        n=0
        for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            if dk and row['Season']!=year[:5]+'20'+year[-2:]:continue
            check(dk or row['Div']==lg,'Liga distinta')
            d=datetime.strptime(row['Date'],'%d/%m/%Y').date().isoformat()
            check(year[:4]+'-07-01'<=d<'20'+year[-2:]+'-07-01','Fuera de temporada')
            if year==SEASONS[2]:check(d<='2026-12-22','Cambio en bloque archivado')
            time=row['Time'].strip()
            time=datetime.strptime(time,'%H:%M').strftime('%H:%M') if time else '99:99'
            key=(d,time,lg,*(row[k].strip() for k in names))
            n+=1
            yield key,{k:row.get(k) for k in use}
        check(n==int(meta['partidos']),'Cambio en el número de partidos')

def index(rows):
    out={}
    ids=set()
    for key,values in rows:
        ident=key[:1]+key[2:]
        check(ident not in ids and key[3] and key[4] and key[3]!=key[4],'Identidad ambigua o duplicada')
        ids.add(ident)
        out[key]=values
    return dict(sorted(out.items()))

def odds(row,book,market,closing=False):
    try:prices=tuple(Fraction(row[k]) for k in columns(book,market,closing))
    except (KeyError,ValueError,ZeroDivisionError,TypeError):return None
    return prices if min(prices)>1 else None

def basket(row,year,m,close):
    codes=BASKETS[year] if m=='1X2' else ('B365','BFE')
    used={b:v for b in codes if (v:=odds(row,b,m,close))}
    if len(used)<2:return None,tuple(used)
    return tuple(sum(c)/len(used) for c in zip(*used.values())),tuple(used)

def fair(price,shin=False):
    if price is None:return None
    q=tuple(1/Fraction(o) for o in price)
    s=sum(q)
    if not shin or abs(s-1)<=1e-12:return tuple(i/s for i in q)
    if s<1:return None
    lo,hi=0.,1.
    v=[float(i*i/s) for i in q]
    for _ in range(100):
        z=(hi+lo)*.5
        p=tuple(2*t/(z+sqrt(z*z+4*(1-z)*t)) for t in v)
        if abs(sum(p)-1)<=1e-14:
            if len(p)==2:
                check(abs(p[0]-float(q[0]-(s-1)/2))<=1e-10,'Shin binario')
            return p if min(p)>0 and max(p)<1 else None
        if sum(p)>1:lo=z
        else:hi=z
    return None

@dataclass(frozen=True)
class Preview:
    avg:tuple|None
    custom:tuple|None
    best:tuple|None
    single:tuple|None
    v2:tuple|None
    members:tuple

def preview(row,year,m,v2=None):
    own,members=basket(row,year,m,False) if year in BASKETS else (None,())
    return Preview(odds(row,'Avg',m),own,odds(row,'Max',m),odds(row,'B365',m),v2,members)

def pick(p,offers,t):
    edge=[i*o-1 for i,o in zip(p,offers,strict=True)]
    i=max(range(len(edge)),key=edge.__getitem__)
    return (i,str(offers[i]),'apuesta') if edge[i]>=Fraction(t,100) else (None,None,'umbral')

def decide(prev,rule,t,variant,common=False):
    if common and (not prev.avg or not prev.custom):return None,None,'sin_ambos_consensos'
    if rule=='R3':
        check(variant.startswith('avg'),'R3 sin cesta')
        if prev.v2 is None:return None,None,'sin_V2'
        p=prev.v2
    else:
        market=prev.custom if variant.startswith('cesta') else prev.avg
        if not market:return None,None,'sin_consenso_previo'
        p=fair(market,variant.endswith('shin'))
        if not p:return None,None,'shin_previo_invalido'
    o=prev.best if rule=='R1' else prev.single
    if not o:return None,None,'sin_precio_previo'
    return pick(p,o,t)

def normalize(text):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',text.lower().replace('ı','i')))

def validprob(p):
    check(len(p)==3 and all(isfinite(x) and x>0 for x in p) and abs(sum(p)-1)<1e-5,'Terna incorrecta')
    return tuple(p)

def v2prob(row,day,sealed=False):
    if sealed:
        utc=lambda d:datetime.fromisoformat(d.replace('Z','+00:00')).astimezone(timezone.utc)
        check(row['V2']['hasta']<day and utc(row['emitido'])<=utc(row['V2_cal']['emitido'])<utc(row['inicio'])
              and row['V2_cal']['version']=='V2-T080','Sello incompatible o tardío')
        return validprob(row['V2_cal']['probabilidad'])
    check(row['hasta']<row['corte']<=day<='2026-12-22','Corte incompatible')
    v=[p**1.25 for p in validprob(row['probabilidad'])]
    return tuple(p/sum(v) for p in v)

def archive(pre):
    def load(name):
        data=(source_root()/'modelo_europa'/name).read_bytes()
        check(hashed(data)==PINNED[name],'Edición V2 diferente')
        return json.loads(data)
    panel,season,alias,clubs=map(load,PINNED)
    check(panel['metodo']['version']=='v2_combinada' and season['season']==SEASONS[2],'Versión V2')
    mapping={}
    for key in pre:
        d,_,lg,h,a=key
        def team(s):return alias[lg].get(s,normalize(clubs.get(lg,{}).get(s,s)))
        k=(LEAGUE[lg],d,team(h),team(a))
        check(k not in mapping and k[2]!=k[3],'Alias ambiguo')
        mapping[k]=key
    ident=lambda g:tuple(g[t] for t in ('liga','fecha','jornada','local','visita'))
    forecasts={}
    missing=[]
    seen=set()
    for g in season['games']+season['historial']:
        if g['fecha']>'2026-12-22' or g['jornada']<2:continue
        row=panel['juegos'][g['key']]
        lg,d,w,h,a=ident(g)
        k=(lg,d,normalize(h),normalize(a))
        check(ident(row)==ident(g) and k not in seen,'Error de identidad V2')
        seen.add(k)
        p=v2prob(row,d)
        if k in mapping:forecasts[mapping[k]]=p
        else:missing.append(k)
    check(len(seen)==1320 and missing==[('LaLiga','2026-12-09','rayovallecano','athleticclub')],'Revisar cruce V2')
    excluded=[k for k in forecasts if not odds(pre[k],'B365','1X2')]
    check(len(excluded)==96 and all(k[2]=='DNK' for k in excluded),'Cobertura inesperada R3')
    return forecasts
