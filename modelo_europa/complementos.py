"""Complementos 2026/27 para investigación privada. Ejecutar manualmente con --descargar.
11footy (CC BY-NC 4.0), PL Catalogue (uso no comercial). Solo agregados por club.
"""
from pathlib import Path
import collections, csv, io, json, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
import actual as a

FILES='england.premier-league spain.la-liga italy.serie-a germany.bundesliga france.ligue-1'.split()
FOLDER=a.ROOT.parent/'tmp'
FOLDER.mkdir(exist_ok=True)
def fetch():
    def pull(url):
        with urllib.request.urlopen(url,timeout=65) as res:return res.read()
    base='https://raw.githubusercontent.com/oladeeayo/pl-catalogue/main/data/2026-27/'
    api='https://api.github.com/repos/oladeeayo/pl-catalogue/commits?path=data/2026-27/players.csv&per_page=100'
    release=json.loads(pull('https://api.github.com/repos/fm-devlab/11footy-dataset/releases/latest'))
    for file in FILES:
        target=FOLDER/(file+'.csv.zip')
        url=next(i['browser_download_url'] for i in release['assets'] if i['name']==target.name)
        target.write_bytes(pull(url))
    for name in ['fixtures.csv','gws/merged_gw.csv']:
        (FOLDER/Path(name).name).write_bytes(pull(base+name))
    def aggregate(c):
        day=c['commit']['committer']['date'][:10]
        rows=a.records(pull(base.replace('main',c['sha'])+'players.csv'))
        counts=collections.Counter(r['team'] for r in rows if r['status']=='i')
        return [day,c['sha'],{r['team']:counts[r['team']] for r in rows}]
    with ThreadPoolExecutor(4) as pool:
        reports=list(pool.map(aggregate,json.loads(pull(api))))
    (FOLDER/'reports.json').write_text(json.dumps(reports))

def pl(s):
    return {'Coventry City':'Coventry','Hull City':'Hull','Ipswich Town':'Ipswich'}.get(s,s)
def table(z,key):
    return csv.DictReader(io.TextIOWrapper(z.open(key+'.csv'),encoding='utf-8-sig'))
def supplement(f,file):
    # El cruce por club se infiere con varios resultados coincidentes de la temporada.
    # Solo se admite un partido si la fecha, ambos clubes y el marcador coinciden.
    results={a.identity(f,r):(int(r['ft_home']),int(r['ft_away'])) for r in a.read(f,'results')}
    index=collections.defaultdict(list)
    for (d,h,v),goal in results.items():index[d,goal].append((h,v))
    with zipfile.ZipFile(FOLDER/(file+'.csv.zip')) as z:
        votes=collections.defaultdict(collections.Counter)
        past={}
        for r in table(z,'matches'):
            d=r['local_date']
            if not ('2026-07-01'<=d<=str(a.TODAY) and r['home_goals']):continue
            goal=int(r['home_goals']),int(r['away_goals'])
            ids=r['home_team_id'],r['away_team_id']
            past[r['match_id']]=d,goal,ids
            for teams in index[d,goal]:
                for i,j in zip(ids,teams):votes[i][j]+=1
        mapping={i:t.most_common(1)[0][0] for i,t in votes.items() if max(t.values())>=3}
        assert len(mapping)==len(set(mapping.values()))
        forms={(r['match_id'],r['team_id']):r['formation'] for r in table(z,'match_team_sheets') if r['match_id'] in past}
        shots=collections.defaultdict(list)
        for r in table(z,'shots'):
            if r['match_id'] in past and r['layer']=='tracked' and r['xg']:
                shots[r['match_id'],r['team_id']].append(float(r['xg']))
    out={}
    for mid,(day,goal,ids) in past.items():
        k=(day,*(mapping.get(i) for i in ids))
        if results.get(k)!=goal:continue
        row=out['|'.join(k)]={'form':[forms.get((mid,i)) for i in ids]}
        if all(shots[mid,i] for i in ids):
            row.update(xg=[round(sum(shots[mid,i]),3) for i in ids],source='11footy')
    if f.startswith('ENG'):
        add_pl(out,results,(FOLDER/'merged_gw.csv').read_bytes(),(FOLDER/'fixtures.csv').read_bytes())
    print(f,len(out),collections.Counter(r.get('source') for r in out.values()))
    return out

def add_pl(out,results,performances,fixtures):
    xg=collections.defaultdict(list)
    for p in a.records(performances):
        if p['expected_goals'] and int(p['minutes'])>0:
            xg[p['fixture_id'],pl(p['team'])].append(float(p['expected_goals']))
    for r in a.records(fixtures):
        k=r['kickoff_time'][:10],pl(r['home_team']),pl(r['away_team'])
        if k not in results or not r['home_score'] or results[k]!=(float(r['home_score']),float(r['away_score'])):continue
        values=[xg[r['fixture_id'],t] for t in k[1:]]
        if all(len(v)>=11 and sum(v)>0 for v in values):
            out.setdefault('|'.join(k),{}).update(xg=[round(sum(v),3) for v in values],source='PL Catalogue')

def refresh_pl():
    """Actualizar la Premier como máximo una vez al día. Conservar los cortes originales."""
    path=a.CACHE/'contexto.json'
    if a.SEASON!='2627' or not path.exists():return
    data=json.loads(path.read_bytes())
    today=str(a.TODAY)
    if data.get('checked')==today:return
    f=next(k for k in a.FOLDERS if k.startswith('ENG_'))
    url='https://raw.githubusercontent.com/oladeeayo/pl-catalogue/main/data/2026-27/'
    def get(name):
        with urllib.request.urlopen(url+name,timeout=15) as res:return res.read()
    with ThreadPoolExecutor(2) as ex:
        appearances,fixtures=ex.map(get,['gws/merged_gw.csv','fixtures.csv'])
    results={a.identity(f,r):(int(r['ft_home']),int(r['ft_away'])) for r in a.read(f,'results')}
    fresh={}
    add_pl(fresh,results,appearances,fixtures)
    for k,v in fresh.items():
        row=data['matches'][f].setdefault(k,{})
        if not row.get('xg'):row.update(v)
    # Usar la fecha del último cambio de jugadores, no la de la descarga de un archivo viejo.
    api='https://api.github.com/repos/oladeeayo/pl-catalogue/commits?path=data/2026-27/players.csv&per_page=1'
    with urllib.request.urlopen(api,timeout=10) as res:revision=json.load(res)[0]
    day=revision['commit']['committer']['date'][:10]
    if day not in data['reports'] and day<=today:
        with urllib.request.urlopen(url.replace('/main/','/'+revision['sha']+'/')+'players.csv',timeout=15) as res:
            rows=a.records(res.read())
        counts=collections.Counter(pl(r['team']) for r in rows if r['status']=='i')
        clubs={pl(r['team']):counts[pl(r['team'])] for r in rows}
        if len(clubs)==20:data['reports'][day]=dict(revision=revision['sha'],clubs=clubs)
    data['checked']=today
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8')
    temp.replace(path)

if __name__=='__main__':
    assert a.SEASON=='2627'
    if '--descargar' in sys.argv:fetch()
    reports={}
    for day,sha,counts in reversed(json.loads((FOLDER/'reports.json').read_bytes())):
        if len(counts)==20:reports[day]=dict(revision=sha,clubs={pl(k):n for k,n in counts.items()})
    print('Fechas de bajas',len(reports))
    data=dict(matches={f:supplement(f,file) for f,file in zip(a.FOLDERS,FILES)},reports=reports)
    path=a.CACHE/'contexto.json'
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8')
    tmp.replace(path)
