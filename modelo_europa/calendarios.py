"""OpenFootball CC0. Repositorios football.json y europe."""
import json, urllib.request, datetime, re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from preparar import DATA,table
L={'en':'Premier League','es':'LaLiga','it':'Serie A','de':'Bundesliga','fr':'Ligue 1','nl':'Eredivisie',
   'pt':'Primeira Liga','be':'Bélgica','tr':'Süper Lig','dk':'Superliga'}
def get(k):
    league,season=k
    ref=f'{season}-{str(season+1)[-2:]}'
    dk=league=='dk'
    path=(f'europe/master/denmark/{ref}_dk1.txt' if dk else f'football.json/master/{ref}/{league}.1.json')
    file=DATA/path.split('/')[-1] if dk else DATA/(ref+'_'+league+'.json')
    url='https://raw.githubusercontent.com/openfootball/'+path
    if not file.exists():
        with urllib.request.urlopen(url,timeout=25) as response: file.write_bytes(response.read())
    data=file.read_text(encoding='utf-8-sig')
    if dk:
        games=[];day=''
        for line in data.splitlines():
            s=line.strip()
            dt=re.match(r'^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d+)',s)
            if dt:
                month='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(dt[1])+1
                day=datetime.date(season+int(month<7),month,int(dt[2])).isoformat()
            m=re.search(r'^(?:\d\d?:\d\d\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s|$)',s)
            if m and day:games.append(dict(date=day,team1=m[1].strip(),team2=m[2].strip(),score=[int(m[3]),int(m[4])]))
    else:games=json.loads(data)['matches']
    rows=[]
    for g in games:
        score=g.get('score')
        if isinstance(score,dict):score=score.get('ft')
        if not isinstance(score,list) or len(score)!=2 or not all(isinstance(x,int) for x in score):continue
        if g['date']>datetime.date.today().isoformat():continue
        if league=='be' and not re.match(r'^(Matchday |\d+\. Round$)',g.get('round','')):continue
        if dk and len(rows)>=132:break
        rows.append(dict(liga=L[league],temporada=ref,fecha=g['date'],local=g['team1'],visita=g['team2'],gL=score[0],gV=score[1],fuente=url))
    return rows
if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    keys=[(l,s) for l in L if l!='dk' for s in (2024,2025)]+[('dk',2024)]+[(l,2026) for l in ['en','es','de','fr','it','nl','pt']]
    with ThreadPoolExecutor(4) as ex: groups=list(ex.map(get,keys))
    for rows in groups:
        if not rows:continue
        freq=Counter(x[k] for x in rows for k in ['local','visita'])
        print(rows[0]['liga'],rows[0]['temporada'],len(rows),len(freq),min(freq.values()),max(freq.values()),max(x['fecha'] for x in rows))
    table('calendarios.csv',sorted([r for g in groups for r in g],key=lambda r:r['fecha']))
