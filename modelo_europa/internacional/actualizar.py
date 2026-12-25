"""Actualización tras el cierre del panel nacional. Un error conserva el panel válido anterior."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timezone
from pathlib import Path
import json
import requests
from descargar import BASE,CACHE,CODES,get
from generar import main,read,validate

UEFA={'champions':'uefa.champions','europa':'uefa.europa','conference':'uefa.europa.conf'}
def current_cup(key):
    code=UEFA[key]
    cache=BASE.parent/'v2/paso11/resultados/torneos.json'
    cup=read(cache)['copas'][key]
    def fetch(url):
        r=requests.get(url,timeout=20)
        r.raise_for_status()
        return r.json()
    url=f'https://site.api.espn.com/apis/v2/sports/soccer/{code}/standings?season=2026'
    src=fetch(url)
    entries=src['children'][0]['standings']['entries']
    rows=[]
    for t in entries:
        stats={s['name']:s['value'] for s in t['stats'] if s.get('value') is not None}
        rows.append(dict(id=t['team']['id'],equipo=t['team']['displayName'],**dict(zip(
          'pos pj g e p gf gc dg pts'.split(),[int(stats[k]) for k in
          'rank gamesPlayed wins ties losses pointsFor pointsAgainst pointDifferential points'.split()]))))
    if len(rows)!=36:raise ValueError('Clasificación UEFA incompleta')
    cup['tabla']=sorted(rows,key=lambda row:row['pos'])
    future={g['id']:g for g in cup['partidos'] if g['goles'] is None}
    for month in sorted({g['fecha'][:7].replace('-','') for g in future.values()}):
        data=fetch(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard?dates={month}&limit=500')
        for ev in data['events']:
            if ev['id'] not in future or ev['season']['slug']!='league-phase':continue
            sides=sorted(ev['competitions'][0]['competitors'],key=lambda c:c['homeAway']!='home')
            g=future[ev['id']]
            if g['ids']!=[c['team']['id'] for c in sides]:raise ValueError('Cruce cambiado')
            g.update(utc=ev['date'],fecha=ev['date'][:10])
            if ev['status']['type']['completed']:g['goles']=[int(c['score']) for c in sides]
    validate(cup['tabla'],[g for g in cup['partidos'] if g['goles'] is not None])
    return cup

def refresh():
    CACHE.mkdir(exist_ok=True)
    stop=date.fromisoformat(read(BASE.parent/'salida/temporada_2627.json')['updated'][:10])
    months=[]
    for shift in range(-1,4):
        yr,m=divmod(stop.year*12+stop.month-1+shift,12)
        months.append(f'{yr}{m+1:02}')
    with ThreadPoolExecutor(4) as pool:
        for key,status in pool.map(get,CODES+months):
            if not isinstance(status,int):raise ValueError((key,status))
        cups=dict(zip(UEFA,pool.map(current_cup,UEFA)))
    tmp=CACHE/'uefa.tmp'
    tmp.write_text(json.dumps(dict(consulta=datetime.now(timezone.utc).isoformat(),copas=cups),
                              ensure_ascii=False),encoding='utf8')
    tmp.replace(CACHE/'uefa.json')
    main()

if __name__=='__main__':refresh()
