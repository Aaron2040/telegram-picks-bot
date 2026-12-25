"""Fuentes deportivas públicas del proyecto. Solo conserva los campos necesarios en caché privada."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.request import urlopen
from urllib.error import HTTPError
from .. import registro as r
from ..r3.datos import frozen,require
from ..r2.entrenar import identity
import actual
import verificar_actas as va

HERE=Path(__file__).resolve().parent
CACHE=r.REG.parent/'r4_1'/'actas'
API='https://site.api.espn.com/apis/site/v2/sports/soccer/'


def index():
    refs, real=frozen()
    matches={}
    for folder,league in actual.FOLDERS.items():
        keys={(g.day,*g.sides):g for g in refs if g.league==league}
        for key,(mid,teams) in va.matches(folder,keys).items():
            g=keys[key]
            require(mid not in matches,'ID repetido')
            require(tuple(int(teams[k][2]) for k in ('home','away'))==real[g],'Marcador de control')
            matches[mid]=dict(**identity(g),id=r.gid(identity(g)),evento=mid,
                equipos=[str(teams[k][0]) for k in ('home','away')],codigo=va.LEAGUE[folder])
    require(len(matches)==1320,'Cobertura de identidades incompleta')
    return matches


def compact(e):
    out=[]
    for i,x in enumerate(e.get('details',[])):
        kind=x['type'].get('text','')
        if not (x.get('scoringPlay') or x.get('redCard') or 'yellow' in kind.lower() or 'red' in kind.lower()):
            continue
        out.append([i,kind,str(x.get('team',{}).get('id','')),x.get('clock',{}).get('displayValue',''),
                    bool(x.get('scoringPlay')),bool(x.get('redCard')),
                    [str(a.get('id','')) for a in x.get('athletesInvolved',[])]])
    sides={s['homeAway']:s for s in e['competitors']}
    pair=[sides[k] for k in ('home','away')]
    return dict(id=str(e['id']),fecha=e['date'],equipos=[str(x['team']['id']) for x in pair],
                marcador=[int(x['score']) for x in pair],eventos=out)


def download(item):
    (code,month),ids=item
    file=CACHE/(code+'_'+month+'.json')
    if file.exists():return len(read(file)['partidos'])
    url=API+code+'/scoreboard?dates='+month
    for i in range(2):
        time.sleep(.7+i)
        try:
            with urlopen(url,timeout=18) as stream:
                doc=json.load(stream)
            games={}
            for row in doc['events']:
                if row['id'] not in ids or not row['status']['type']['completed']:continue
                rec=compact(row['competitions'][0])
                require(rec['id']==row['id'] and rec['id'] not in games,'Evento incoherente')
                games[rec['id']]=rec
            payload=dict(url=url,captura=r.iso(r.now()),partidos=games)
            with file.open('x',encoding='utf8') as stream:
                json.dump(payload,stream,ensure_ascii=False)
            return len(games)
        except HTTPError as ex:
            if ex.code in (401,403,429):raise
            if i:print(code,month,ex.code)
        except (OSError,ValueError,KeyError) as ex:
            if i:print(code,month,type(ex).__name__)
    return 0


def read(file):
    return json.loads(file.read_bytes())


def collect():
    games=index()
    CACHE.mkdir(exist_ok=True,parents=True)
    file=CACHE/'identidades.json'
    if not file.is_file():
        with file.open('x',encoding='utf8') as h:json.dump(games,h,ensure_ascii=False)
    require(games==read(file),'Cambió el corte de partidos')
    groups=defaultdict(set)
    for mid,g in games.items():
        groups[g['codigo'],g['fecha'][:7].replace('-','')].add(mid)
    with ThreadPoolExecutor(max_workers=2) as pool:
        print('Partidos recibidos',sum(pool.map(download,sorted(groups.items()))),'consultas',len(groups))


if __name__=='__main__':collect()
