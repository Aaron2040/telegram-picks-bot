"""X14. Solo estadísticas deportivas locales. No cargar los registros de cuotas."""
import csv,io,zipfile
from collections import defaultdict,Counter
from pathlib import Path
import duckdb
from ..x13.datos import read,dump,save,keys,LG,MOD,ROOT,BASE,ensure,digest,csvrows,np
from ..x13.ampliacion.fuentes import CODES,FOOT
from ..x13.ampliacion.enlace import group,match
from ..x6.motor import norm

HERE=Path(__file__).resolve().parent
PR=HERE/'privado'
OLD=ROOT/'tmp/x13-dev/modelo_europa/v2/paso15/x13/privado'
HF=OLD/'amplia'
CUR=('acierto_pase','pases','centros','centros_buenos','entradas','largos','area','distancia','xg_tiro')
LAST=('duelos','regates','claves','intercepciones')
PESOS={'L':1.,'U':.5,'C':.25}
def key(g):return g['lg'],g['day'],g['h'],g['a']
def number(s):
    if s is None or s=='':return None
    try:x=float(s)
    except ValueError:return None
    return x if np.isfinite(x) and x>=0 else None

def maps(ref):
    grouped=group(ref)
    def build(data):
        result=defaultdict(dict)
        for k,games in group(data).items():
            if k[0] not in LG or not grouped[k]:continue
            for team,club in match(games,grouped[k]).items():
                ensure(result[k[1]].setdefault(team,club)==club,'Cruce ambiguo')
        return result
    feed=read(HF/'feed.json')
    for g in feed:g['y']=int(g['day'][:4])-int(g['day'][5:7]<'07')
    for lg,filename in FOOT.items():
        if lg not in LG:continue
        with zipfile.ZipFile(HF/(filename+'.csv.zip')) as z:
            for m in rows(z,'matches'):
                if '2026-07-01'<=m['local_date']<='2026-12-22':
                    feed.append(dict(lg=lg,day=m['local_date'],y=2026,h=m['home_team_id'],a=m['away_team_id']))
    return build(read(HF/'soccer.json')),build(feed)

def attach(games,lg,day,h,a,goals,values):
    g=games.get((lg,day,h,a))
    if not g or list(g['z']['goles'])!=goals:return
    for k,pair in values.items():
        vals=[number(v) for v in pair]
        if None in vals:continue
        if k=='acierto_pase' and any(v>100 or v==0 for v in vals):continue
        if k=='pases' and min(vals)<50:continue
        if k in ('area','centros_buenos') and sum(vals)==0:continue
        if k=='area' and 'remates' in g['z'] and any(i>j for i,j in zip(vals,g['z']['remates'])):continue
        g['t'].setdefault(k,vals)

def soccer(index,lookup):
    con=duckdb.connect(config={'threads':2})
    for f in ('fixtures','match_stats','fixture_players','fixture_players_stats_flat'):
        con.read_parquet(str(HF/(f+'.parquet'))).create_view(f)
    # Medias por aparición informada, nunca se atribuye cero a una ausencia.
    fields=['duels_total','dribbles_attempts','passes_key','tackles_interceptions']
    def avg(col):
        return f'CASE WHEN count(q.{col})>=6 THEN avg(q.{col}) END AS {col}'
    data=con.sql(f"""
    WITH club AS (SELECT p.fixture_id,p.team_id,{','.join(map(avg,fields))}
        FROM fixture_players p JOIN fixture_players_stats_flat q
         ON q.fixture_player_id=p.id AND q.fixture_id=p.fixture_id AND q.player_id=p.player_id
         WHERE q.games_minutes>0 GROUP BY ALL)
    SELECT f.league_id,f.date_utc,f.home_team_id,f.away_team_id,f.goals_home,f.goals_away,
         s.home_pass_accuracy,s.away_pass_accuracy,s.home_shots_inside_box,s.away_shots_inside_box,
         {','.join('h.'+k+',a.'+k for k in fields)}
    FROM fixtures f JOIN match_stats s ON f.id=s.fixture_id
    LEFT JOIN club h ON h.fixture_id=f.id AND h.team_id=f.home_team_id
    LEFT JOIN club a ON a.fixture_id=f.id AND a.team_id=f.away_team_id
    WHERE f.status='FT' AND f.date_utc>='2021-07-01' AND f.date_utc<'2026-07-01'
         AND f.league_id IN {tuple(CODES)} ORDER BY f.date_utc,f.id""").fetchall()
    for code,dt,h,a,x,y,*items in data:
        names=lookup[dt.year-int(dt.month<7)]
        attach(index,CODES[code],str(dt.date()),names.get(h),names.get(a),[x,y],
               dict(zip(('acierto_pase','area',*LAST),zip(items[::2],items[1::2]))))

def rows(z,t):
    with z.open(t+'.csv') as s:yield from csv.DictReader(io.TextIOWrapper(s,encoding='utf-8-sig'))

def feed(index,lookup):
    fields={'pases':'passes','centros':'crosses','centros_buenos':'accurate_crosses','entradas':'tackles','largos':'long_balls'}
    for lg,filename in FOOT.items():
        with zipfile.ZipFile(HF/(filename+'.csv.zip')) as z:
            matches={}
            for g in rows(z,'matches'):
                day=g['local_date']
                if not '2021-07-01'<=day<='2026-12-22' or g['extra_time_played']!='0':continue
                if not (g['home_goals'].isdigit() and g['away_goals'].isdigit()):continue
                teams=lookup[int(day[:4])-int(day[5:7]<'07')]
                target=(lg,day,teams.get(g['home_team_id']),teams.get(g['away_team_id']))
                if target in index:matches[g['match_id']]=(target,g)
            stats={(s['match_id'],s['team_id']):s for s in rows(z,'match_team_statistics')
                   if s['match_id'] in matches and s['layer']=='feed'}
            shots=defaultdict(list)
            for p in rows(z,'shots'):
                if p['match_id'] in matches and p['layer']=='tracked' and p['period'] in ('1','2'):
                    shots[p['match_id'],p['team_id']].append(p)
            for mid,(target,g) in matches.items():
                sides=[(mid,g[k+'_team_id']) for k in ('home','away')]
                values={}
                if all(i in stats for i in sides) and sum(number(stats[i][f]) or 0 for i in sides for f in ('fouls','corners'))>0:
                    values={k:[stats[i][f] for i in sides] for k,f in fields.items()}
                if all(shots[i] for i in sides):
                    for k,f in [('distancia','distance_m'),('xg_tiro','xg')]:
                        nums=[[number(v[f]) for v in shots[i]] for i in sides]
                        if all(None not in p for p in nums):values[k]=[np.mean(p) for p in nums]
                    values['area']=[sum(v['zone'] in ('penalty_area','six_yard_box') for v in shots[i]) for i in sides]
                attach(index,*target,[int(g['home_goals']),int(g['away_goals'])],values)

CUPS={'ENG_CUP_efl-cup':'ENG_EFL','ENG_CUP_fa-cup':'ENG_FA','ESP_CUP_copa-del-rey':'ESP_REY',
      'ITA_CUP_coppa-italia':'ITA_CI','GER_CUP_dfb-pokal':'GER_DFB','POR_CUP_taca-de-portugal':'POR_PT',
      'NED_CUP_knvb-beker':'NED_NL','FRA_CUP_coupe-de-france':'FRA_FR','UEFA_1_champions-league':'UCL',
      'UEFA_1_europa-league':'UEL','UEFA_1_conference-league':'UECL'}
def current(index):
    # Usar los nombres de la entrega. No vincular por marcador.
    aliases=defaultdict(set)
    for g in index.values():
        if g['y']==2026:
            for team in (g['h'],g['a']):
                aliases[team.split('/')[-1]].add(team)
    import ast
    from ..x13.datos import f
    for mapping in [*f.mappings()[1].values(),ast.literal_eval(f.literal(f.MOD/'copas.py','EXTRA'))]:
        for raw,name in mapping.items():
            if norm(name) in aliases:aliases[norm(raw)].update(aliases[norm(name)])
    for p in sorted((MOD/'datos/openmatchday_2627').glob('*results.csv')):
        lg=CUPS.get(p.name.split('_results')[0],p.name[:3])
        if lg not in CODES.values():continue
        for row in csvrows(p):
            if not (row['ft_home'].isdigit() and row['ft_away'].isdigit()):continue
            clubs=[]
            for side in ('home','away'):
                token=norm(row[side])
                options=aliases[token]
                clubs.append(lg+'/'+token if lg in LG else next(iter(options)) if len(options)==1 else None)
            values={k:[row[s+'_'+f] for s in ('home','away')] for k,f in
                    [('pases','passes'),('centros','crosses'),('centros_buenos','crosses_acc'),('area','box_shots')]}
            if all(number(x) and number(x)>50 for x in values['pases']):
                ok=[number(row[s+'_passes_acc']) for s in ('home','away')]
                if None not in ok:values['acierto_pase']=[100*x/float(t) for x,t in zip(ok,values['pases'])]
            attach(index,lg,row['date'],*clubs,[int(row['ft_home']),int(row['ft_away'])],values)

def run():
    PR.mkdir(exist_ok=True)
    data=read(HF/'union.json')+read(OLD/'2026.json')
    data=[dict(g,t={}) for g in data if not g['h'].startswith('ext/') and not g['a'].startswith('ext/')]
    index={key(g):g for g in data}
    ensure(len(index)==len(data),'Partido duplicado')
    lookup,foot=maps(data)
    soccer(index,lookup)
    feed(index,foot)
    current(index)
    out=[]
    for (lg,y),sample in sorted(group(data).items()):
        out.append(dict(liga=lg,inicio=y,clase=sample[0]['kind'],partidos=len(sample),
            **{k:sum(k in g['t'] for g in sample) for k in CUR+LAST}))
    for kind in 'LUC':
        for old in (True,False):
            s=[g for g in data if g['kind']==kind and (g['y']<2026)==old]
            print(kind,old,len(s),Counter(k for g in s for k in g['t']))
    dump(HERE/'cobertura.csv',out)
    save(PR/'datos.json',sorted(data,key=keys))

if __name__=='__main__':run()
