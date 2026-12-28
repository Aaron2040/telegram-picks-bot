"""Muestra alemana de Hudl StatsBomb Open Data, investigación local."""
from ..x14.contexto import HERE as BASE14, PR as ORIGINAL, read, save, np, ensure, digest
from pathlib import Path
import json, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
PR=HERE/'privado'
ROOT_SB='https://raw.githubusercontent.com/statsbomb/open-data/master/data/'

def fetch(name):
    p=PR/('sb_'+name.replace('/','_')+'.json')
    if p.exists():return read(p)
    for i in range(2):
        try:
            with urllib.request.urlopen(ROOT_SB+name+'.json',timeout=32) as r: data=json.load(r)
            ensure(isinstance(data,list) and data,'Sin datos')
            save(p,data)
            return data
        except OSError:
            if i:raise
            time.sleep(2)

def visible(frame):
    # Rival sin balón ante pase. Solo cuando se ven sus diez jugadores de campo.
    xy=[(120-p['location'][0],p['location'][1]) for p in frame if not p['teammate'] and not p['keeper']]
    if len(xy)!=10:return None
    xs,ys=zip(*xy)
    return (sorted(xs)[1],max(xs)-min(xs),max(ys)-min(ys))

def extract(m):
    match=str(m['match_id'])
    try:
        events=fetch('events/'+match)
        frames={q['event_uuid']:q['freeze_frame'] for q in fetch('three-sixty/'+match)}
    except OSError:
        print('Falta',match,flush=True);return None
    ids=[m[s+'_team'][s+'_team_id'] for s in ('home','away')]
    press=[0,0]
    passing=[0,0]
    pos=[[],[]]
    for q in events:
        if q['period'] not in (1,2):continue
        s=ids.index(q['team']['id'])
        if q['type']['name']=='Pressure' and q['location'][0]>=60:press[s]+=1
        if q['type']['name']!='Pass' or q['team']['id']!=q['possession_team']['id'] or 'type' in q['pass']:continue
        passing[1-s]+=1
        if q['id'] in frames:
            sample=visible(frames[q['id']])
            if sample:pos[1-s].append(sample)
    measures=[(np.median(z,axis=0).tolist() if len(z)>=5 else [None]*3) for z in pos]
    return dict(day=m['match_date'],goals=[m['home_score'],m['away_score']],
                home=m['home_team']['home_team_name'],away=m['away_team']['away_team_name'],
                press=press,passing=passing,complete=list(map(len,pos)),position=measures)
def collect():
    PR.mkdir(exist_ok=True)
    ms=fetch('matches/9/281')
    ensure(len(ms)==34,'Revisar temporada')
    with ThreadPoolExecutor(3) as pool:
        out=[g for g in pool.map(extract,ms) if g]
    save(PR/'directo.json',out)
    print(len(out),'partidos',sum(sum(g['complete']) for g in out),'fotogramas completos')
if __name__=='__main__':collect()
