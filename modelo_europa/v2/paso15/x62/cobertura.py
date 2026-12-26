"""Solo antecedentes. No se crean objetivos, cortes de validación ni pérdidas en 2025/26."""
import csv,json,math
from collections import defaultdict,Counter
from datetime import datetime
from pathlib import Path
import numpy as np
from ..x1.desarrollo import datos as d
from ..x6 import motor as m
from .. import registro as r

HERE=Path(__file__).resolve().parent
ALIASES=json.loads((r.HERE/'historicos/alias.json').read_bytes())
def club(code,team):
    return code+'/'+ALIASES[d.src.FD[code]].get(team,d.src.norm(team))

def history():
    fields='country league season_year match_date home_team away_team home_score away_score possession_home possession_away'.split()
    leagues,names=d.src.mappings()
    extra=defaultdict(set)
    for x in d.filtered(d.src.V/'fuentes/xgmind.csv','season_year',{'2025'},fields):
        code=leagues.get((x['country'],x['league']))
        if code not in d.src.FD:continue
        teams=tuple(code+'/'+d.src.norm(names[code].get(x[k],x[k])) for k in fields[4:6])
        if d.src.fraction(x['possession_home'],x['possession_away']):
            extra[code,x['match_date'],teams].add(tuple(float(x[k]) for k in fields[6:]))
    out=defaultdict(list)
    folder=d.src.DATA/'footballdata'
    seen=set()
    for code,label in d.src.FD.items():
        dk=code=='DEN'
        cols=('Date Home Away HG AG Res'.split() if dk else
              'Date HomeTeam AwayTeam FTHG FTAG FTR Div'.split()+[s+v for s in 'HA' for v in d.METRICS.values()])
        rows=(d.filtered(folder/'DNK.csv','Season',{'2025/2026'},cols) if dk else
              d.src.columns(folder/'2526'/(label+'.csv'),cols))
        for row in rows:
            when=datetime.strptime(row['Date'],'%d/%m/%Y').date().isoformat()
            if not '2025-07-01'<=when<'2026-07-01' or row.get('Div',label)!=label:
                raise ValueError('Campaña o división incorrecta')
            a,b,h,v,res=[row[k] for k in cols[1:6]]
            teams=club(code,a),club(code,b)
            if teams[0]==teams[1] or any((when,t) in seen for t in teams):
                raise ValueError('Conflicto de identidad')
            seen.update((when,t) for t in teams)
            y=np.full((2,12),np.nan)
            y[:,0]=[int(h),int(v)]
            if min(y[:,0])<0 or res!=('H' if int(h)>int(v) else 'D' if int(h)==int(v) else 'A'):
                raise ValueError('Registro de goles incompatible')
            for metric,suffix in d.METRICS.items():
                pair=[row.get(s+suffix,'') for s in 'HA']
                if all(k.isdigit() for k in pair):y[:,m.FIELDS.index(metric)]=list(map(int,pair))
            if (y[:,1]<y[:,2]).any():y[:,1:3]=np.nan
            z=extra.get((code,when,teams),set())
            if len(z)==1:
                values=next(iter(z))
                if tuple(y[:,0])==values[:2]:y[:,10]=values[2:]
            out[code].append((m.day(when),0,teams,y,'',when))
    if set(out)!=set(r.FOLDERS):raise ValueError('Liga sin fuente')
    return out

def current():
    panel=json.loads(r.BASE.read_bytes())
    games={m.identity(g):g for g in panel['games']+panel['historial'] if g.get('real') and g['jornada']>=2}
    if len(games)!=1320 or any(not '2026-07-01'<=k[0]<='2026-12-22' for k in games):
        raise ValueError('Corte descriptivo incorrecto')
    return games

def coverage():
    old=history()
    roster=defaultdict(dict)
    for (_,lg,_,a,b),g in current().items():
        roster[lg][a]=g['local']
        roster[lg][b]=g['visita']
    path=HERE/'cobertura_club.csv'
    with path.open('w',encoding='utf8',newline='') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(['liga','club','antecedentes','primero','ultimo',*m.FIELDS,'fuente'])
        for lg,clubs in sorted(roster.items()):
            missing=[]
            for t,name in sorted(clubs.items()):
                seq=sorted([v for v in old[lg] if t in v[2]],key=lambda v:v[0])
                if not seq:missing.append(name)
                n=Counter(i for row in seq for i in range(12) if np.isfinite(row[3][:,i]).all())
                w.writerow([lg,name,len(seq),seq[0][-1] if seq else '',seq[-1][-1] if seq else '',
                            *[n[i] or 'ND' for i in range(12)],
                            ('FD + XGM' if n[10] else 'FD') if seq else 'Sin cruce'])
            print(lg,len(clubs)-len(missing),len(clubs),', '.join(missing))
if __name__=='__main__':coverage()
