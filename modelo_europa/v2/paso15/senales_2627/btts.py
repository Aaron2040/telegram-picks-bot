"""Recupera precios de ambas selecciones a partir de revisiones públicas anteriores al partido."""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict, Counter
import json, io, csv, math, sys, re, time, urllib.request, urllib.error, urllib.parse, statistics
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT),str(HERE.parent/'mercado_2627'),str(HERE.parent/'historicos'),str(ROOT/'modelo_europa')]
import comparar as ref
from modelo_europa.v2.paso15 import registro as r
from actual import identity
CACHE=HERE/'privado'/'om'
API='https://api.github.com/repos/oladeeayo/open-matchday/commits?'
BASE='https://raw.githubusercontent.com/oladeeayo/open-matchday/'
def fetch(url):
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'LuckyGuy-Research/1.0'}), timeout=24) as response:
                data=response.read(18000000)
                if len(data)>=18000000:raise ValueError('Tamaño de archivo')
                return data
        except urllib.error.HTTPError as e:
            if e.code==404:return None
            if n==2 or e.code in (403,429):raise
        except OSError:
            if n==2:raise
        time.sleep(1+n*2)
def save(p,obj):
    with p.open('x',encoding='utf8') as out:json.dump(obj,out,ensure_ascii=False,allow_nan=False)
def load(p):
    return json.loads(p.read_bytes())
def revisions(f):
    index=CACHE/(f+'.json')
    if not index.exists():
        path=f'data/{f}/odds_markets_2627.csv'
        rows=json.loads(fetch(API+urllib.parse.urlencode({'path':path,'per_page':100})))
        save(index,[dict(rev=x['sha'],utc=x['commit']['committer']['date']) for x in rows])
    data=load(index)
    if len(data)>=100:raise ValueError('Historial paginado')
    return sorted(data,key=lambda x:x['utc'],reverse=True)
def snapshot(f,v,kind):
    sha=v['rev']
    if not re.fullmatch('[a-f0-9]{40}',sha):raise ValueError('Revisión inválida')
    p=CACHE/(f+'_'+sha+'_'+kind+'.json')
    if not p.exists():
        raw=fetch(BASE+sha+'/data/'+f+'/odds_'+kind+'_2627.csv')
        items=[]
        if raw is not None:
            for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
                if kind=='fixtures' or (row.get('scope')=='full_time' and row.get('market')=='both_teams_to_score' and row.get('selection') in ('yes','no')):
                    items.append(row)
        save(p,items)
        time.sleep(.18)
    return load(p)

def fair(rows,ids):
    pairs=defaultdict(lambda:defaultdict(set))
    for x in rows:
        if (x['match_id'],x['event_id'])!=ids or not x['bookmaker']:continue
        try:price=float(x['odds'])
        except (TypeError,ValueError):continue
        if math.isfinite(price) and 1<price<=100000:
            pairs[x['bookmaker'].strip().casefold()][x['selection']].add(price)
    p=[]
    for b in pairs.values():
        if len(b['yes'])==len(b['no'])==1:
            yes,no=1/next(iter(b['yes'])),1/next(iter(b['no']))
            p.append(yes/(yes+no))
    return (statistics.median(p),len(p)) if len(p)>=2 else None

def recover(folder,goals):
    name=r.FOLDERS[folder[:3]]
    targets={key for key in goals if key[0]==name}
    result={}
    revs=revisions(folder)
    for v in revs:
        day=v['utc'][:10]
        # Todo el fichero debe existir en Git en una fecha anterior al encuentro.
        candidates={key for key in targets if key not in result and day<key[1] and
                    (date.fromisoformat(key[1])-date.fromisoformat(day)).days<=14}
        if not candidates:continue
        wanted=defaultdict(list)
        for item in snapshot(folder,v,'fixtures'):
            try:
                d,h,a=identity(folder,item)
                key=(name,d,int(item['gw']),h,a)
                if key not in candidates:continue
                t=r.parse(item['update_utc'])
                kick=r.parse(item['kickoff_utc'])
                ids=(item['match_id'],item['event_id'])
                if not all(ids) or kick.date().isoformat()!=d or not t<=r.parse(v['utc'])<kick:continue
                wanted[key].append((ids,item))
            except (ValueError,TypeError,KeyError):continue
        if not wanted:continue
        prices=snapshot(folder,v,'markets')
        for key,fixtures in wanted.items():
            if len(fixtures)!=1:continue
            ids,item=fixtures[0]
            info=fair(prices,ids)
            if not info:continue
            prob,n=info
            result[key]=dict(key=key,rev=v['rev'],utc=v['utc'],update=item['update_utc'],kick=item['kickoff_utc'],books=n,prob=prob)
    print(folder[:3],len(revs),len(result),flush=True)
    return list(result.values())

def main():
    CACHE.mkdir(parents=True,exist_ok=True)
    games,_=ref.source()
    folders=sorted(p.stem[:-len('_fixtures')] for p in (r.MOD/'datos/openmatchday_2627').glob('*_1_*_fixtures.csv') if p.stem[:3] in r.FOLDERS)
    if len(folders)!=10:raise ValueError('Ligas')
    with ThreadPoolExecutor(max_workers=4) as pool:
        output=[item for data in pool.map(lambda f:recover(f,games),folders) for item in data]
    save(CACHE.parent/'btts.json',output)
    print('Total',len(output))
if __name__=='__main__':main()
