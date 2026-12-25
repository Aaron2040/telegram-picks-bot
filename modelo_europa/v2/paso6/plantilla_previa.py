"""Perfiles individuales históricos. La predicción nunca recibe el acta del partido objetivo."""
import sys
from pathlib import Path
HERE6=Path(__file__).resolve().parent
P5=HERE6.parent/'paso5'
sys.path.insert(0,str(P5))
from senales import *
from senales import prepare as previous_inputs
from entrenamiento import statistics_history,stat_regression
OUT=HERE6/'resultados'
LABELS={'P':'V2 presión','XI':'V2 once','V2':'V2 once y bajas'}
XIF=['gol_asistencia_90','tiros_puerta_90','minutos_previos','cambios_previstos',
     'faltas_90','concesion_defensas_rival','paradas_portero_rival']
EXTRA={'P':EXTRA['P'],'XI':EXTRA['P']+XIF,'V2':EXTRA['P']+XIF+['bajas','bajas_rival']}

def write(path,x):
    OUT.mkdir(exist_ok=True)
    tmp=OUT/(path+'.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
    tmp.replace(OUT/path)

def table(path,rows):
    with (OUT/path).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),delimiter=';')
        w.writeheader()
        w.writerows(rows)

def role(pos):
    if pos=='G':return 'G'
    if pos.startswith('CD') or pos in ('SW','LB','RB'):return 'D'
    if pos in ('F','LF','RF','RCF') or pos.startswith('CF'):return 'A'
    return 'M'

def load_profiles(ms):
    raw=defaultdict(dict)
    for f in a.FOLDERS:
        for p in a.read(f,'players'):
            if not p['player_id'] or not p['name'] or (p.get('starter')!='1' and not float(p.get('minutes') or 0)):continue
            key=f,a.identity(f,p),p['side']
            raw[key][p['player_id']]=p
    groups={}
    for i,m in enumerate(ms):
        if m.panel and m.score is not None:
            f=LEAGUES[m.league]
            k=(m.day,m.panel['local'],m.panel['visita'])
            groups[i]=[raw[f,k,w] for w in 'HA']
            assert all(sum(p['starter']=='1' for p in squad.values())==11 for squad in groups[i])
    reports=read(a.CACHE/'complemento_ligas.json')['reports']
    reports['ENG']=read(a.CACHE/'contexto.json')['reports']
    return groups,reports

def availability(m,w,reports):
    team=m.panel['local' if not w else 'visita']
    last=m.day
    for day,d in sorted(reports.get(LEAGUES[m.league][:3],{}).items(),reverse=True):
        if day>FREEZE or day>=last or not 0<(date.fromisoformat(m.day)-date.fromisoformat(day)).days<=10:continue
        count=d.get('clubs',{}).get(team)
        if count is not None:
            assert count>=0
            return day,int(count)
    return None,None

def forecast_lineup(ms,h,groups):
    # Un jugador cuenta una vez por partido. Peso reducido para suplentes y apariciones antiguas.
    roster=defaultdict(list)
    for j,(i,w) in enumerate(reversed(h[-15:])):
        for key,p in groups[i][w].items():
            roster[key].append((j,p,i,w))
    if not roster:return [],[],None
    graded=[]
    for key,records in roster.items():
        priority=0.
        for j,p,_,_ in records:
            played=min(90.,float(p.get('minutes') or 0))/90
            priority+=2**(-j/2.4)*(.76*(p['starter']=='1')+.24*played)
        graded.append((priority,key,role(records[0][1]['position'])))
    graded.sort(reverse=True)
    # Uno en portería y un mínimo por línea, completando las plazas por peso de titularidad.
    selected=[]
    for line,n in [('G',1),('D',3),('M',2),('A',1)]:
        selected.extend([t for t in graded if t[2]==line][:n])
    for item in graded:
        if len(selected)>=11:break
        if item not in selected and item[2]!='G':selected.append(item)
    if len(selected)!=11 or not any(z=='G' for _,_,z in selected):return [],[],None
    names=[];ids=[];v=defaultdict(list)
    for _,key,pos in sorted(selected,key=lambda item:'GDMA'.index(item[2])):
        records=roster[key]
        names.append(records[0][1]['name']);ids.append(key)
        hist=defaultdict(float)
        for j,p,i,w in records:
            scale=2**(-j/6)
            minutes=min(90.,float(p.get('minutes') or 0))
            if not minutes:continue
            hist['minutes']+=scale*minutes
            # Los campos no informados no cuentan como ceros.
            for field in ('goals','assists','sot','fouls_committed'):
                if p.get(field) not in (None,''):
                    hist[field]+=scale*float(p[field])
                    hist['time_'+field]+=scale*minutes/90
            if p['starter']=='1' and pos=='D':
                hist['conceded']+=scale*ms[i].score[1-w]
                hist['starts']+=scale
            if pos=='G' and minutes>=85 and inv.pair((p.get('saves'),p.get('goals_conceded')),True):
                score=ms[i].score[1-w]
                faced=ms[i].panel['real'][1-w][2]
                own=ms[i].panel['autogoles'][1-w]
                if int(p['goals_conceded'])==score and int(p['saves'])+score-own==faced:
                    hist['faced']+=scale*faced
                    hist['saved']+=scale*int(p['saves'])
        def rate(k,center):
            return (hist[k]+4*center)/(hist['time_'+k]+4) if hist['time_'+k]>0 else np.nan
        v['mins'].append(hist['minutes'])
        if pos!='G':
            v['goals'].append(rate('goals',.13)+rate('assists',.09))
            v['sot'].append(rate('sot',.45))
            v['fouls'].append(rate('fouls_committed',1.1))
        if hist['starts']>0:v['def'].append((hist['conceded']+6*1.35)/(hist['starts']+6))
        if hist['faced']>0:v['save'].append((hist['saved']+35*.70)/(hist['faced']+35))
    prev={k for k,p in groups[h[-1][0]][h[-1][1]].items() if p['starter']=='1'}
    def avg(k):
        l=[x for x in v[k] if np.isfinite(x)]
        return sum(l)/len(l) if l else np.nan
    values=[avg('goals'),avg('sot'),avg('mins'),len(set(ids)-prev),avg('fouls'),avg('def'),avg('save')]
    return names,ids,values

def player_blocks(ms,groups,reports):
    memory=defaultdict(list)
    xi=np.full((len(ms),2,len(XIF)),np.nan)
    absence=np.full((len(ms),2,2),np.nan)
    audit={}
    for i,m in enumerate(ms):
        if not m.panel:continue
        audit[i]=[]
        for w,c in enumerate(m.clubs):
            past=[(j,u) for j,u in memory[m.league,c] if ms[j].day<m.day and ms[j].week<m.week]
            names,ids,values=forecast_lineup(ms,past,groups)
            stamp,count=availability(m,w,reports)
            if count is not None:
                absence[i,w,0]=absence[i,1-w,1]=math.log1p(count)
            if values is not None:
                xi[i,w,:5]=values[:5]
                xi[i,1-w,5:]=values[5:]
            audit[i].append(dict(titulares=names,ids=ids,partidos=len(past),repiten=11-values[3] if values else None,
                ultima=ms[past[-1][0]].day if past else None,bajas=count,parte=stamp))
        if i in groups:
            for w,c in enumerate(m.clubs):memory[m.league,c].append((i,w))
    return xi,absence,audit

def prepare_six(ms):
    x,prior,versions,ext,*_=previous_inputs(ms)
    xi,absence,trace=player_blocks(ms,*load_profiles(ms))
    base=ext['P']
    variants={'P':base,'XI':np.concatenate([base,xi],axis=2),'V2':np.concatenate([base,xi,absence],axis=2)}
    return x,prior,versions,variants,trace
