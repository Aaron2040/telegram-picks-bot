"""Calendarios por id de club y capturas de titulares con hora UTC anterior al inicio."""
import json
import time
from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.error import HTTPError
import threading
from collections import Counter
import actual as a
from verificar_actas import LEAGUE,matches

BASE='https://site.api.espn.com/apis/site/v2/sports/soccer/'
DIR=a.CACHE/'previa'
TOUR={a.FOLDERS[f]:k for f,k in LEAGUE.items()}
EXTRA='uefa.champions uefa.europa uefa.europa.conf eng.league_cup eng.fa esp.copa_del_rey ita.coppa_italia ger.dfb_pokal fra.coupe_de_france ned.cup por.taca.portugal'.split()
stop=threading.Event()
def club_ids(games):
    ids={}
    for folder,l in a.FOLDERS.items():
        keys={(g['fecha'],g['local'],g['visita']) for g in games if g['liga']==l and g.get('real')}
        for key,(_,pair) in matches(folder,keys).items():
            for pos,s in enumerate(['home','away']):
                tid=str(pair[s][0])
                assert ids.setdefault(tid,key[pos+1])==key[pos+1]
    return ids

def parse(t):
    d=datetime.fromisoformat(t.replace('Z','+00:00'))
    if d.tzinfo is None:raise ValueError('Hora sin zona')
    return d.astimezone(timezone.utc)

def write(p,obj):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    tmp.replace(p)

def board(args):
    code,month=args
    f=DIR/(code+'_'+month+'.json')
    if f.exists() and (month<datetime.now(timezone.utc).strftime('%Y%m') or time.time()-f.stat().st_mtime<5400):
        return 'cache'
    if stop.is_set():return 'interrumpido'
    try:
        time.sleep(.42)
        source=BASE+code+'/scoreboard?dates='+month
        with urlopen(source,timeout=12) as res:d=json.load(res)
        rows=[]
        for e in d['events']:
            c=e['competitions'][0]
            status=e['status']['type']
            pair={p['homeAway']:p for p in c['competitors']}
            if e['date'][:7].replace('-','')!=month or set(pair)!=set(('home','away')):continue
            final=bool(status['completed'])
            if not final and status['state']!='pre':continue
            # Si hubo prórroga o penaltis el resultado no necesariamente es el de los 90 minutos.
            if final and status['name']!='STATUS_FULL_TIME':continue
            if not final and status['name']!='STATUS_SCHEDULED':continue
            sides=[pair[s] for s in ('home','away')]
            rows.append([str(e['id']),e['date'],[str(p['team']['id']) for p in sides],
                         [int(p['score']) for p in sides] if final else None,
                         [p['team']['displayName'] for p in sides]])
        write(f,dict(source=source,code=code,rows=rows))
        return 'ok'
    except HTTPError as e:
        if e.code in (403,429):stop.set()
        return e.code
    except (KeyError,IndexError,ValueError,TypeError,OSError) as err:return type(err).__name__

def months(s,e):
    while s<=e:
        yield s.strftime('%Y%m')
        s=(s.replace(day=1)+timedelta(days=32)).replace(day=1)

def refresh(data):
    DIR.mkdir(exist_ok=True,parents=True)
    games=data['games']+data['historial']
    first=min(datetime.fromisoformat(g['fecha']).date() for g in games)
    current=first.replace(month=7,day=1)
    tasks={(TOUR[g['liga']],g['fecha'][:7].replace('-','')) for g in data['games'] if not g.get('real')}
    tasks.update((k,m) for k in list(TOUR.values())+EXTRA for m in months(first-timedelta(days=365),current-timedelta(days=1)))
    with ThreadPoolExecutor(2) as ex:
        res=Counter(ex.map(board,sorted(tasks, key=lambda x:x[1],reverse=True)))
    print('Calendario previo',res)

def index(games):
    ids=club_ids(games)
    old={}
    fixtures={}
    for f in sorted(DIR.glob('*_??????.json')):
        doc=json.loads(f.read_bytes())
        for mid,kick,teams,score,names in doc['rows']:
            if not any(t in ids for t in teams):continue
            h,v=[ids.get(t,'@'+t) for t in teams]
            if score is None:
                fixtures[doc['code'],kick[:10],h,v]=dict(id=mid,kick=kick,code=doc['code'],teams=teams)
            elif kick[:10]<f'{a.YEAR}-07-01':
                old[mid]=(kick[:10],h,v,score[0],score[1],doc['code'],names)
    for path in DIR.glob('once-*.json'):
        saved=json.loads(path.read_bytes())
        fx=saved['fixture']
        if parse(saved['when'])>=parse(fx['kick']):continue
        h,v=[ids.get(t,'@'+t) for t in fx['teams']]
        fixtures.setdefault((fx['code'],fx['kick'][:10],h,v),fx)
    return list(old.values()),fixtures

def capture(doc,fx,now):
    c=doc['header']['competitions'][0]
    if str(c['id'])!=fx['id'] or c['status']['type']['state']!='pre':return
    if c['status']['type']['name']!='STATUS_SCHEDULED' or parse(c['date'])!=parse(fx['kick']):return
    if not 0<(parse(fx['kick'])-now).total_seconds()<=7200:return
    teams={str(t['team']['id']):t['roster'] for t in doc['rosters']}
    starters=[{str(p['athlete']['id']):p['athlete']['displayName'] for p in teams[team]
               if p.get('starter') is True} for team in fx['teams']]
    if all(len(x)==11 for x in starters) and not set(starters[0]).intersection(starters[1]):
        return dict(fixture=fx,when=now.isoformat(),starters=starters)

def lineup(fx,online=False):
    if not fx:return
    p=DIR/('once-'+fx['id']+'.json')
    now=datetime.now(timezone.utc)
    prev=None
    if p.exists():
        saved=json.loads(p.read_bytes())
        if saved['fixture']==fx and parse(saved['when'])<parse(fx['kick']):
            prev=saved
            if not online or (now-parse(saved['when'])).total_seconds()<240:return saved
    if online and 0<(parse(fx['kick'])-now).total_seconds()<=7200:
        try:
            with urlopen(BASE+fx['code']+'/summary?event='+fx['id'],timeout=7) as res:
                v=capture(json.load(res),fx,datetime.now(timezone.utc))
            if v:
                if prev and v['starters']==prev['starters']:return prev
                write(p,v)
                return v
        except (KeyError,OSError,ValueError,TypeError,IndexError):pass
    if online:return lineup(fx,False)

if __name__=='__main__':
    data=json.loads(a.OUT.read_bytes())
    refresh(data)
    h,fx=index(data['games']+data['historial'])
    print('Anteriores',len(h),Counter(k[-2] for k in h))
    print('Programados con fecha UTC',sum((TOUR[g['liga']],*a.matchkey(g)[1:]) in fx for g in data['games'] if not g['real']))
