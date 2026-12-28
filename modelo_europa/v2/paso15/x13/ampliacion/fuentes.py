"""Lectura de copias educativas locales. Nunca se escriben datos de V2."""
from ..datos import *
import duckdb,zipfile,io
HERE=Path(__file__).resolve().parent
A=PR/'amplia'
CODES=dict(zip((1,5,7,11,9,13,14,15,16,30,89,90,91,95,96,97,98,99,100,101,102),
 (*LG,'UCL','UEL','UECL','ENG_FA','ENG_EFL','ESP_REY','GER_DFB','ITA_CI','FRA_FR','POR_PT','NED_NL')))
FOOT={"ENG":"england.premier-league","FRA":"france.ligue-1","GER":"germany.bundesliga","ITA":"italy.serie-a","ESP":"spain.la-liga","UCL":"european-cups.champions-league","UEL":"european-cups.europa-league","UECL":"european-cups.conference-league"}
HF=['shots_total','shots_on_goal','corners','fouls','yellow_cards','red_cards','offsides','blocked_shots',None,'possession']
FT=['shots','shots_on_target','corners','fouls','yellow_cards','red_cards','offsides','shots_blocked','saves','possession_percent']
def valid(z):
    def integer(v):return v is not None and 0<=v<150 and float(v).is_integer()
    out={k:list(map(int,p)) for k,p in z.items() if all(map(integer,p))}
    if all(v is not None and np.isfinite(v) for v in z.get('posesion',())) and 'posesion' in z:out['posesion']=z['posesion']
    if 'posesion' not in out or abs(sum(out['posesion'])-100)>.15 or min(out['posesion'])<=0:return {}
    if not sum(out.get('remates',())):return {}
    if sum(out.get('faltas',()))==0 and sum(out.get('corners',()))==0:return {}
    for key in ('arco','bloqueados'):
        if key in out and any(x>y for x,y in zip(out[key],out['remates'])):del out[key]
    if 'arco' in out and 'paradas' in out and any(x>y for x,y in zip(out['paradas'],out['arco'][::-1])):del out['paradas']
    return out

def soccer():
    con=duckdb.connect(config={'threads':2})
    for t in ('fixture_players_stats_flat','fixture_players','fixtures','match_stats'):
        con.read_parquet(str(A/(t+'.parquet'))).create_view(t)
    cols=','.join(s+'_'+k for k in HF if k for s in ['home','away'])
    table=con.sql(f"""
        WITH goalies AS (
         SELECT p.fixture_id,p.team_id,
            CASE WHEN count(*)=count(q.goals_saves) AND sum(q.games_minutes)>=85
                 THEN sum(q.goals_saves) END AS saves
         FROM fixture_players p JOIN fixture_players_stats_flat q
            ON q.fixture_player_id=p.id AND q.fixture_id=p.fixture_id AND q.player_id=p.player_id
         WHERE q.games_position='G' AND q.games_minutes>0 GROUP BY ALL)
        SELECT f.league_id,f.date_utc,f.home_team_id,f.away_team_id,f.goals_home,f.goals_away,
               gh.saves,ga.saves,{cols}
        FROM fixtures f LEFT JOIN match_stats s ON s.fixture_id=f.id
        LEFT JOIN goalies gh ON gh.fixture_id=f.id AND gh.team_id=f.home_team_id
        LEFT JOIN goalies ga ON ga.fixture_id=f.id AND ga.team_id=f.away_team_id
        WHERE f.status='FT' AND f.date_utc>='2021-07-01' AND f.date_utc<'2026-07-01'
          AND f.league_id IN {tuple(CODES)} ORDER BY f.date_utc,f.id""").fetchall()
    for lg,dt,h,a,x,y,sh,sa,*v in table:
        if x is None or y is None or h==a:continue
        pairs=iter(zip(v[::2],v[1::2]))
        z=valid({k:next(pairs) if field else (sh,sa) for k,field in zip(F[1:],HF)})
        code=CODES[lg]
        yield dict(y=dt.year-int(dt.month<7),lg=code,day=str(dt.date()),stamp=dt.strftime('%Y-%m-%dT%H:%M'),
                   h=h,a=a,score=[int(x),int(y)],z=z)

def footy():
    def rows(t):
        with z.open(t+'.csv') as f:yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig'))
    for code,file in FOOT.items():
        with zipfile.ZipFile(A/(file+'.csv.zip')) as z:
            data={(s['match_id'],s['team_id']):s for s in rows('match_team_statistics') if s['layer']=='feed'}
            for g in rows('matches'):
                day=g['local_date']
                if not '2021-07-01'<=day<'2026-07-01' or g['extra_time_played'] not in ('0','','false'):continue
                sides=[data.get((g['match_id'],g[s+'_team_id'])) for s in ('home','away')]
                if not all(sides) or not g['home_goals'].isdigit() or not g['away_goals'].isdigit():continue
                fields=valid({k:[float(s[name]) if s[name] else None for s in sides] for k,name in zip(F[1:],FT)})
                if fields:yield dict(lg=code,day=day,stamp=g['kickoff_utc'][:16].replace(' ','T'),h=g['home_team_id'],
                        a=g['away_team_id'],score=[int(g['home_goals']),int(g['away_goals'])],z=fields)

def ingest():
    for file,fn in [('soccer',soccer),('feed',footy)]:
        path=A/(file+'.json')
        if not path.exists():save(path,list(fn()))
        data=read(path)
        print(file,len(data),Counter(k for g in data for k in g['z']),flush=True)

if __name__=='__main__':ingest()
