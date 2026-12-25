"""Descarga solo estadísticas agregadas públicas de ESPN. Conserva la caché al fallar."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json, time, requests

BASE = Path(__file__).resolve().parent
CACHE = BASE / 'fuentes'
CODES = 'eng esp ita ger fra ned por bel tur den'.split()
def get(key):
    league=key in CODES
    url=(f'https://site.api.espn.com/apis/v2/sports/soccer/{key}.1/standings?season=2026' if league else
         f'https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.friendly/scoreboard?dates={key}&limit=500')
    for n in range(3):
        try:
            r=requests.get(url,timeout=20)
            r.raise_for_status()
            data=r.json()
            rows=[]
            if league:
                for entry in data['children'][0]['standings']['entries']:
                    team=entry['team']
                    stats={s['name']:s.get('value') for s in entry['stats']}
                    rows.append(dict(id=team['id'],equipo=team['displayName'],**dict(zip(
                        'pos pj g e p gf gc dg pts'.split(),[int(stats[k]) for k in
                         'rank gamesPlayed wins ties losses pointsFor pointsAgainst pointDifferential points'.split()]))))
                assert len(rows) in (12,18,20),len(rows)
            else:
                assert len(data['events'])<500
                for event in data['events']:
                    status=event['status']['type']['name']
                    if status not in ('STATUS_FULL_TIME','STATUS_SCHEDULED'): continue
                    teams=sorted(event['competitions'][0]['competitors'],key=lambda c:c['homeAway']!='home')
                    if len(teams)!=2 or not all(c.get('team',{}).get('id') for c in teams): continue
                    if any(c['team']['displayName']=='TBD' for c in teams): continue
                    rows.append(dict(id=event['id'],utc=event['date'],fecha=event['date'][:10],liga='amistosos',
                        equipos=[c['team']['displayName'] for c in teams],ids=[c['team']['id'] for c in teams],
                        paises=[c['team'].get('abbreviation') for c in teams],
                        goles=[int(c['score']) for c in teams] if status=='STATUS_FULL_TIME' else None))
            f=CACHE/(key+'.json')
            tmp=f.with_suffix('.tmp')
            tmp.write_text(json.dumps(dict(url=url,consulta=datetime.now(timezone.utc).isoformat(),datos=rows),ensure_ascii=False),encoding='utf8')
            tmp.replace(f)
            return key,len(rows)
        except Exception as exc:
            if n==2: return key,str(exc)[:120]
            time.sleep(1+n)
if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    months=[str(100*y+m) for y in (2025,2026,2027) for m in range(1,13 if y!=2027 else 4)]
    with ThreadPoolExecutor(4) as pool:
        for result in pool.map(get,CODES+months): print(*result,flush=True)
