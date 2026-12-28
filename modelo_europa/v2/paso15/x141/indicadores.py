"""Indicadores indirectos de actividad y estructura. Sin información del encuentro objetivo."""
from ..x14.contexto import (maps,key,read,save,dump,digest,ensure,HF,FOOT,CODES,duckdb,
                             np,rows,zipfile,number,defaultdict,group,norm)
from .sb import BASE14,HERE,PR,ORIGINAL
FORM=('defensas','punta','lineas')
NEW=FORM+('oleadas','intensidad','cuota','ancho_tiro','profundidad_tiro')
def form(a,b):
    out=[]
    for s in [a,b]:
        if not s:return {}
        try:x=list(map(int,s.split('-')))
        except ValueError:return {}
        if len(x)<3 or sum(x)!=10 or min(x)<1:return {}
        out.append([x[0],x[-1],len(x)])
    return dict(zip(FORM,map(list,zip(*out))))

def waves(events,stats):
    if not all(k in stats and None not in stats[k] for k in ['remates','corners']):return {}
    result=[]
    for side in range(2):
        ev=sorted(events[side])
        if not ev or sum(x[2] for x in ev)!=stats['corners'][side] or len(ev)!=stats['remates'][side]+stats['corners'][side]:
            return {}
        result.append(sum(a[0]==b[0] and b[1]-a[1]<=2 for a,b in zip(ev,ev[1:]))/len(ev))
    return {'oleadas':result}

def base_fields(g):
    s,t=g['z'],g['t']
    out={}
    if 'entradas' in t and 'pases' in t and 'faltas' in s and None not in s['faltas']:
        out['intensidad']=[100*(t['entradas'][i]+s['faltas'][i])/t['pases'][1-i] for i in (0,1)]
    if 'centros' in t and 'area' in t:
        q=np.add(t['centros'],t['area'])
        if q.sum()>0:out['cuota']=(q/q.sum()).tolist()
    return out

def formations(index,lookup):
    path=PR/'fixture_lineups.parquet'
    ensure(digest(path)=='dcd9181f54df52193877ffd8a41b5d1097b404eb46b4890069c0e4d1c8c13abd','Edición de esquemas')
    db=duckdb.connect(config={'threads':2})
    db.read_parquet(str(HF/'fixtures.parquet')).create_view('f')
    db.read_parquet(str(path)).create_view('lineup')
    for lg,dt,h,a,hg,ag,home,away in db.sql(f"""
         SELECT f.league_id,f.date_utc,f.home_team_id,f.away_team_id,f.goals_home,f.goals_away,
                l.formation,r.formation FROM f JOIN lineup l ON f.id=l.fixture_id AND f.home_team_id=l.team_id
         JOIN lineup r ON f.id=r.fixture_id AND f.away_team_id=r.team_id
         WHERE f.status='FT' AND f.date_utc>='2021-07-01' AND f.date_utc<'2026-07-01'
         AND f.league_id IN {tuple(CODES)} ORDER BY f.id""").fetchall():
        teams=lookup[dt.year-int(dt.month<7)]
        g=index.get((CODES[lg],dt.date().isoformat(),teams.get(h),teams.get(a)))
        if g and list(g['z']['goles'])==[hg,ag]:g['add'].update(form(home,away))
    db.close()

def attack(index,lookup):
    keep={'corner','goal','penalty_goal','shot_off_target','shot_on_target','shot_woodwork','shot_blocked','penalty_miss','penalty_saved'}
    for lg,fn in FOOT.items():
        with zipfile.ZipFile(HF/(fn+'.csv.zip')) as z:
            matches={}
            for g in rows(z,'matches'):
                day=g['local_date']
                if not '2021-07-01'<=day<='2026-12-22' or g['extra_time_played']!='0':continue
                if not (g['home_goals'].isdigit() and g['away_goals'].isdigit()):continue
                teams=lookup[int(day[:4])-int(day[5:7]<'07')]
                sides=(g['home_team_id'],g['away_team_id'])
                m=index.get((lg,day,teams.get(sides[0]),teams.get(sides[1])))
                if m and list(m['z']['goles'])==[int(g['home_goals']),int(g['away_goals'])]:
                    matches[g['match_id']]=(m,sides)
            sheets={(x['match_id'],x['team_id']):x['formation'] for x in rows(z,'match_team_sheets') if x['match_id'] in matches}
            events=defaultdict(list)
            shots=defaultdict(list)
            for q in rows(z,'match_events'):
                if q['match_id'] not in matches or q['period'] not in ('1','2') or q['kind'] not in keep:continue
                if q['layer']!=('summary' if q['kind'] in ('goal','penalty_goal') else 'play_by_play'):continue
                if q['minute'].isdigit():events[q['match_id'],q['team_id']].append((q['period'],int(q['minute'])+int(q['added_minute'] or 0),int(q['kind']=='corner')))
            for q in rows(z,'shots'):
                if q['match_id'] not in matches or q['period'] not in ('1','2') or q['layer']!='tracked' or q['situation']!='open_play':continue
                x,y=number(q['x_m']),number(q['y_m'])
                if None not in (x,y) and x<=105 and y<=68:shots[q['match_id'],q['team_id']].append((x,y))
            for mid,(g,sides) in matches.items():
                pair=[(mid,s) for s in sides]
                out=g['add']
                if not 'lineas' in out:out.update(form(*(sheets.get(p) for p in pair)))
                out.update(waves([events[p] for p in pair],g['z']))
                if min(len(shots[p]) for p in pair)>=3:
                    out['ancho_tiro']=[float(np.std(np.array(shots[p])[:,1])) for p in pair]
                    out['profundidad_tiro']=[float(np.mean(np.array(shots[p])[:,0])) for p in pair]
def build():
    data=read(ORIGINAL/'datos.json')
    for g in data:g['add']=base_fields(g)
    idx={key(g):g for g in data}
    a,b=maps(data)
    formations(idx,a)
    attack(idx,b)
    coverage=[]
    for (lg,y),gs in sorted(group(data).items()):
        coverage.append(dict(liga=lg,temporada=y,clase=gs[0]['kind'],n=len(gs),**{k:sum(k in g['add'] for g in gs) for k in NEW}))
    for y in (False,True):
        for kind in ('L','U','C'):
            s=[v for v in coverage if (v['temporada']==2026)==y and v['clase']==kind]
            print(y,kind,*(sum(v[k] for v in s) for k in ('n',*NEW)))
    dump(HERE/'cobertura.csv',coverage)
    save(PR/'variables.json',[g['add'] for g in data])

if __name__=='__main__':build()
