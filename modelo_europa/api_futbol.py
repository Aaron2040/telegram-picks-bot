"""Audita el histórico de API-Football. Uso explícito. No modifica el modelo Wyscout."""
import argparse, os, json, time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from preparar import DATA, table
LIGAS={39:'Premier League',140:'LaLiga',135:'Serie A',78:'Bundesliga',61:'Ligue 1',88:'Eredivisie',
       94:'Primeira Liga',144:'Bélgica',203:'Süper Lig',119:'Superliga'}
REQUIRED=['Total Shots','Shots on Goal','Corner Kicks','Fouls','Yellow Cards','Red Cards']
def inspect_match(m):
    stats=m.get('statistics') or []
    teams={s['team']['id']:{k['type']:k.get('value') for k in s['statistics']} for s in stats}
    stat={label:int(len(teams)==2 and all(t.get(label) is not None for t in teams.values())) for label in REQUIRED}
    players=[r['statistics'][0] for t in m.get('players') or [] for r in t['players']
             if r.get('statistics') and (r['statistics'][0].get('games') or {}).get('minutes')]
    stat['jugadores_minutos']=len(players)
    for field,k in [('shots','total'),('shots','on'),('fouls','drawn'),('fouls','committed'),('tackles','total')]:
        stat[field+'_'+k]=sum((p.get(field) or {}).get(k) is not None for p in players)
    return stat

def audit(year,limit,by_league):
    key=os.getenv('API_FOOTBALL_KEY')
    if not key:raise SystemExit('Sin API_FOOTBALL_KEY local. No se hizo ninguna consulta.')
    store=DATA/'api_football'/str(year)
    store.mkdir(exist_ok=True,parents=True)
    calls=0
    def query(**params):
        nonlocal calls
        target=store/('_'.join(str(v) for v in params.values())+'.json')
        if target.exists():return json.loads(target.read_bytes())
        if calls>=limit: return None
        if calls: time.sleep(6.3)
        calls+=1
        request=Request('https://v3.football.api-sports.io/fixtures?'+urlencode(params),headers={'x-apisports-key':key})
        with urlopen(request,timeout=40) as resp:
            result=json.loads(resp.read())
        if result.get('errors') or not result.get('response'):
            raise RuntimeError('Sin respuesta válida. Revisar plan, liga, temporada y cuota en el panel del proveedor.')
        target.write_text(json.dumps(result['response']),encoding='utf8')
        return result['response']
    samples={}
    for league in LIGAS:
        games=query(league=league,season=year)
        if games is None:break
        closed=sorted([r for r in games if r['fixture']['status']['short']=='FT'],key=lambda r:r['fixture']['timestamp'])
        n=min(len(closed),by_league)
        samples[league]=[closed[(2*i+1)*len(closed)//(2*n)] for i in range(n)]
    rows=[]
    for i in range(by_league):
        for league,games in samples.items():
            if len(games)<=i:continue
            fid=games[i]['fixture']['id'];detail=query(id=fid)
            if detail is None:continue
            m=detail[0]
            if m['league']['id']!=league or m['fixture']['id']!=fid:raise ValueError('Identificador incorrecto')
            rows.append(dict(liga=LIGAS[league],id=fid,fecha=m['fixture']['date'],**inspect_match(m)))
    if rows:table('auditoria_api_'+str(year)+'.csv',rows)
    print('Consultas nuevas',calls,'partidos revisados',len(rows))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--temporada',type=int,default=2024)
    parser.add_argument('--limite',type=int,default=30,choices=range(1,101))
    parser.add_argument('--muestra',type=int,default=30,choices=range(1,101))
    a=parser.parse_args()
    audit(a.temporada,a.limite,a.muestra)
