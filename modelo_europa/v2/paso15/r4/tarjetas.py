"""Verifica las expulsiones con las alineaciones y los cambios por jugador."""
from concurrent.futures import ThreadPoolExecutor
import json,time
from urllib.error import HTTPError
from urllib.request import urlopen
from .fuente import CACHE,API,read,require,r

CARDS=CACHE/'tarjetas'


def extract(doc,match,ids):
    comp=doc['header']['competitions'][0]
    require(str(comp['id'])==match['evento'] and comp['date'][:10]==match['fecha']
            and comp['status']['type']['completed'],'Identidad de acta')
    require([str(next(t for t in comp['competitors'] if t['homeAway']==side)['team']['id'])
             for side in ('home','away')]==match['equipos'],'Cruce inválido')
    players={}
    for group in doc['rosters']:
        for person in group['roster']:
            key=str(person['athlete']['id'])
            if key not in ids:continue
            players[key]=dict(equipo=str(group['team']['id']),titular=bool(person['starter']),
               entra=bool(person.get('subbedIn')),sale=bool(person.get('subbedOut')),
               rojas=sum(int(s['value']) for s in person.get('stats',[]) if s['name']=='redCards'))
    events=[]
    for order,event in enumerate(doc['keyEvents']):
        kind=event['type']['text']
        if 'Substitution' in kind or 'Red Card' in kind or event.get('scoringPlay'):
            events.append(dict(orden=order,tipo=kind,equipo=str(event.get('team',{}).get('id','')),
               reloj=event['clock']['displayValue'],segundos=event['clock'].get('value'),
               ids=[str(x.get('athlete',{}).get('id','')) for x in event.get('participants',[])]))
    return dict(id=match['evento'],jugadores=players,eventos=events)


def fetch(job):
    mid,match,ids=job
    dest=CARDS/(mid+'.json')
    if dest.exists():return 1
    url=API+match['codigo']+'/summary?event='+mid
    local=r.MOD.parent/'tmp'/('summary'+mid+'.json')
    for i in range(2):
        try:
            if local.exists():doc=read(local)
            else:
                time.sleep(.55+i)
                with urlopen(url,timeout=15) as response:doc=json.load(response)
            info=extract(doc,match,ids)
            info.update(url=url,captura=r.iso(r.now()),origen='archivo' if local.exists() else 'consulta')
            with dest.open('x',encoding='utf8') as h:json.dump(info,h,ensure_ascii=False)
            return 1
        except HTTPError as exc:
            if exc.code in (401,403,429):raise
        except (OSError,ValueError,KeyError,TypeError) as exc:
            if i:print(mid,type(exc).__name__,flush=True)
    return 0


def run():
    CARDS.mkdir(exist_ok=True)
    matches=read(CACHE/'identidades.json')
    jobs=[]
    for file in sorted(CACHE.glob('*_*.json')):
        for mid,x in read(file)['partidos'].items():
            ids={q[6][0] for q in x['eventos'] if q[5] and q[6]}
            if ids:jobs.append((mid,matches[mid],ids))
    with ThreadPoolExecutor(max_workers=2) as pool:
        print(sum(pool.map(fetch,jobs)),'/',len(jobs))


if __name__=='__main__':run()
