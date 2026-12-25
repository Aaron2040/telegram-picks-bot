"""Tablas y calendario UEFA. Las clasificaciones finales se usan para validar y presentar."""
import csv,json,collections,math
from pathlib import Path
from fuentes_uefa import codes,DATA,HERE
SRC=HERE.parents[1]/'datos/openmatchday_2627'
OUT=HERE/'resultados'
OUT.mkdir(exist_ok=True)
TITLES={'champions':'Champions League','europa':'Europa League','conference':'Conference League'}
URL={'champions':'https://www.uefa.com/uefachampionsleague/standings/','europa':'https://www.uefa.com/uefaeuropaleague/standings/','conference':'https://www.uefa.com/uefaconferenceleague/standings/'}
def read(path):return json.loads(path.read_text(encoding='utf8'))
def dump(f,obj):(OUT/f).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist()),encoding='utf8')
def csvout(f,rows):
    with (OUT/f).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader();w.writerows(rows)
def board(league):
    tab=read(DATA/(league+'_tabla.json'))['respuesta']
    assert tab['season']['year']==2026
    table=[]
    for t in tab['children'][0]['standings']['entries']:
        d={s['name']:int(s['value']) for s in t['stats'] if s.get('value') is not None}
        table.append(dict(pos=d['rank'],equipo=t['team']['displayName'],pj=d['gamesPlayed'],g=d['wins'],e=d['ties'],p=d['losses'],gf=d['pointsFor'],gc=d['pointsAgainst'],dg=d['pointDifferential'],pts=d['points'],id=t['team']['id']))
    assert sorted(t['pos'] for t in table)==list(range(1,37))
    return sorted(table,key=lambda q:q['pos'])
def games(league,t):
    clubs={x['id']:x['equipo'] for x in t}
    rows=[]
    for path in sorted(DATA.glob(league+'_20*.json')):
        for e in read(path)['respuesta']['events']:
            if e['season']['slug']!='league-phase':continue
            assert e['season']['year']==2026
            final=e['status']['type']['completed']
            assert final or e['status']['type']['state']=='pre'
            cp={x['homeAway']:x for x in e['competitions'][0]['competitors']}
            sides=[cp[k] for k in ('home','away')]
            ids=[x['team']['id'] for x in sides]
            rows.append(dict(id=e['id'],utc=e['date'],fecha=e['date'][:10],liga=league,
                equipos=[clubs[j] for j in ids],ids=ids,goles=[int(x['score']) for x in sides] if final else None))
    rows.sort(key=lambda x:(x['utc'],x['id']))
    assert len(set(x['id'] for x in rows))==len(rows)==(108 if league=='conference' else 144)
    seen=collections.defaultdict(set)
    sums=collections.defaultdict(collections.Counter)
    for i,r in enumerate(rows):
        week=i//18+1
        r['jornada']=week
        assert not seen[week].intersection(r['ids'])
        seen[week].update(r['ids'])
        if r['goles'] is None:continue
        for side,k in enumerate(r['ids']):
            a,b=r['goles'][side],r['goles'][1-side]
            sums[k].update(dict(pj=1,g=int(a>b),e=int(a==b),p=int(a<b),gf=a,gc=b,dg=a-b,pts=3*int(a>b)+int(a==b)))
    for club in t:
        assert all(sums[club['id']][k]==club[k] for k in ['pj','g','e','p','gf','gc','dg','pts']),(league,club['equipo'])
    assert sum(x['goles'] is not None for x in rows)==108
    return rows
def enrich(league,rows):
    old=list(csv.DictReader((SRC/('UEFA_1_'+league+'-league_results.csv')).open(encoding='utf-8-sig')))
    oldbase=[x for x in old if x['source']=='fixturedl']
    aliases={}
    assert len(oldbase)==108
    def form(x,i):return (x['date'],i,int(x['ft_home']),int(x['ft_away']))
    def sign(r,i):return (r['fecha'],i,*r['goles'])
    for i,side in enumerate(('home','away')):
        for x in oldbase:
            if x[side] in aliases:continue
            dates={form(y,j) for y in oldbase for j,k in enumerate(('home','away')) if y[k]==x[side]}
            options=[club for club in {a for r in rows for a in r['equipos']} if dates=={sign(r,j) for r in rows if r['goles'] for j,a in enumerate(r['equipos']) if club==a}]
            if len(options)==1:aliases[x[side]]=options[0]
    assert len(set(aliases.values()))==len(aliases)==36,(league,len(aliases))
    base={(x['date'],aliases[x['home']],aliases[x['away']]):x for x in oldbase}
    ids=[]
    for r in rows:
        if r['goles'] is None:continue
        x=base.pop((r['fecha'],*r['equipos']))
        assert int(x['gw'])==r['jornada'] and [int(x['ft_home']),int(x['ft_away'])]==r['goles']
        r['stats']=[[float(x[side+'_'+k]) if x.get(side+'_'+k) else None for k in ('shots','target','corners','fouls','yellow','red','offsides','blocked_shots','saves','possession')] for side in ('home','away')]
    assert not base
    # Los registros ESPN del CSV se cotejan, sin sumarlos a la tabla.
    for x in old:
        if x['source']=='fixturedl':continue
        hit=[r for r in rows if r['fecha']==x['date'] and r['equipos']==[x['home'],x['away']] and r['goles']==[int(x['ft_home']),int(x['ft_away'])]]
        assert len(hit)==1,(x['home'],x['away'])
        ids.append(hit[0]['id'])
    return len(ids)
def collect():
    result={}
    for lg in codes:
        t=board(lg)
        rows=games(lg,t)
        count=enrich(lg,rows)
        result[lg]=dict(tabla=t,partidos=rows,duplicados=count,oficial=URL[lg])
        print(lg,t[0]['equipo'],t[0]['pts'],len(rows),count,flush=True)
    dump('europa.json',result)
    csvout('clasificaciones.csv',[dict(torneo=TITLES[k],**r) for k,v in result.items() for r in v['tabla']])
    dump('procedencia.json',[{k:v for k,v in read(f).items() if k!='respuesta'} for f in sorted(DATA.glob('*.json'))])
if __name__=='__main__':collect()
