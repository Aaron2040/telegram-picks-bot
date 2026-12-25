"""Identidades y partes temporales, posesión y saques. Los resultados de la fecha objetivo solo se leen para puntuar."""
import sys,unicodedata,re,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
P6=HERE.parent/'paso6'
sys.path.insert(0,str(P6))
import plantilla_previa as p6
from plantilla_previa import *
from fuentes import PUBLIC,BASE as PROVIDERS
import bandas,fuentes_recientes
OUT=HERE/'resultados'
LABELS={'P':'V2 presión','XI':'V2 anterior','NOM':'V2 nombres','V2':'V2 nombres y posesión'}
previous=p6.EXTRA['V2']
nom=previous+['titulares_ausentes','titulares_ausentes_rival']
EXTRA={'P':p6.EXTRA['P'],'XI':previous,'NOM':nom,'V2':nom+['posesion_relativa']}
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
def norm(x):
    return ' '.join(re.findall('[a-z]+',unicodedata.normalize('NFKD',x.casefold().replace('ø','o').replace('ł','l')).encode('ascii','ignore').decode()))
def identity(names,roster):
    # Únicamente el plantel previo del club. No se cruza por apellido entre clubes.
    opts={norm(s) for s in names if s and len(norm(s))>2}
    candidates={k:norm(p['name']) for k,p in roster.items()}
    eq=[k for k,v in candidates.items() if v in opts]
    if len(eq)==1:return eq[0]
    if eq:return
    last={s for s in opts if len(s)>=4}
    candidates=[k for k,v in candidates.items() if any(v.endswith(' '+s) or (s.endswith(' '+v) and len(v)>=5) for s in last)]
    if len(candidates)==1:return candidates[0]

def bulletins():
    index=defaultdict(list)
    for f in sorted(PUBLIC.glob('*.json')):
        packet=read(f)
        code=f.name[:3]
        if packet['day']>FREEZE:continue
        per=defaultdict(list)
        for row in packet['players']:
            team=row.get('team_name',row.get('team'))
            if code in ('NED','POR'):team=fuentes_recientes.name(code,team)
            if code=='ENG':team={'Coventry City':'Coventry','Hull City':'Hull','Ipswich Town':'Ipswich'}.get(team,team)
            if row.get('name'):names=[row['name']]
            else:names=[' '.join([row['first_name'],row['second_name']]),row['web_name']]
            if row['status'] not in ('s','i'):continue
            per[team].append((names,row['status']))
        index[code].append((packet['day'],packet.get('round'),packet['url'],per,packet.get('projected',{})))
    return index

def allowed(m,team,index):
    code=LEAGUES[m.league][:3]
    snapshot=None
    official=[]
    for day,n,url,players,xi in index.get(code,[]):
        if day>=m.day or day>FREEZE:continue
        if (date.fromisoformat(m.day)-date.fromisoformat(day)).days>10:continue
        if n is not None and n!=m.week:continue
        if n is None:
            if snapshot is None or day>snapshot[0]:snapshot=(day,url,players,xi)
        elif team in players or team in xi:official.append((day,url,players,xi))
    ret=([snapshot] if snapshot else [])+official
    return [(d,u,p.get(team,[]),x.get(team,[])) for d,u,p,x in ret]

def lineup(ms,past,groups,sources):
    # SUB indica que entró desde el banquillo. Se usa la última posición como titular.
    roster={};weights=defaultdict(float);position={};starts=defaultdict(int)
    for j,(i,w) in enumerate(reversed(past[-15:])):
        for k,p in groups[i][w].items():
            roster.setdefault(k,p)
            if p['starter']=='1' and p.get('position') not in (None,'','SUB'):
                position.setdefault(k,p['position'])
                starts[k]+=1
            weights[k]+=2**(-j/2.4)*(.76*(p['starter']=='1')+.24*min(90,float(p.get('minutes') or 0))/90)
    def squad(keep):
        return {i:[{k:dict(p,position=position[k]) for k,p in sq.items() if k in keep and k in position}
                   for sq in groups[i]] for i,w in past[-15:]}
    names,ids,old=forecast_lineup(ms,past,squad(position))
    missing={};suggested=set()
    for day,url,players,projected in sources:
        for aliases,reason in players:
            key=identity(aliases,roster)
            if not key:continue
            missing[key]=dict(jugador=roster[key]['name'],motivo='sanción' if reason=='s' else 'lesión',fecha=day,fuente=url,
                              habitual=key in ids,relevo=None)
        suggested.update(identity([s],roster) for s in projected)
    remaining=set(position)-set(ids)-set(missing)
    swaps=0; keep=set(ids)-set(missing)
    for key in ids:
        if key not in missing:continue
        row=missing[key]
        swaps+=1
        peers=[k for k in remaining if role(position[k])==role(position[key])]
        if not peers:continue
        target=max(peers,key=lambda k:(k in suggested,weights[k]*(1+.4*(position[k]==position[key])),k))
        remaining.remove(target)
        keep.add(target)
        row['relevo']=roster[target]['name']
        row['enPrevia']=target in suggested
    if swaps:
        if len(keep)<11:
            # Se indica una plaza por cubrir antes que afirmar un reemplazo sin historial.
            ids=[k for k in ids if k in keep]+sorted(keep-set(ids))
            names=[roster[k]['name'] for k in ids]
            old=None
        else:
            names,ids,old=forecast_lineup(ms,past,squad(keep))
    assert not set(ids).intersection(missing)
    return names,ids,old,swaps,list(missing.values())
def source_stats(ms):
    games=[m.panel for m in ms if m.panel]
    pos={}
    for f in a.FOLDERS:
        for r in a.read(f,'results'):
            if not r.get('home_possession') or not r.get('away_possession'):continue
            x,y=[float(r[s+'_possession']) for s in ['home','away']]
            if abs(x+y-100)>.15 or min(x,y)<=0:continue
            key=(a.FOLDERS[f],*a.identity(f,r))
            pos[key]=([x,y],[int(r['ft_home']),int(r['ft_away'])])
    initial={a.matchkey(g):g['bandas']['real'] for g in games if (g.get('bandas') or {}).get('real')}
    combined=dict(initial)
    refs={a.matchkey(g):g for g in games if g['real'] is not None}
    conflicts=set()
    for path in sorted([*(HERE.parents[1]/'datos/openmatchday_2627').glob('muestra_7d_*.zip'),*PUBLIC.glob('muestra_7d_*.zip')]):
        with zipfile.ZipFile(path) as z:
            stats={(r['eid'],r['team']):int(r['throw_ins']) for r in a.records(z.read('match_stats.csv')) if r.get('throw_ins','').isdigit()}
            for r in a.records(z.read('matches.csv')):
                name=bandas.CODES.get(r['country']+'~'+r['competition'])
                if not name or r['status']!='FT':continue
                teams=[bandas.ALIASES.get(t,t) for t in (r['home_name'],r['away_name'])]
                key=(name,r['kickoff_utc'][:10],*teams)
                if key not in refs:continue
                if [int(r['score_home']),int(r['score_away'])]!=[t[0] for t in refs[key]['real']]:continue
                vals=[stats.get((r['eid'],s)) for s in ('1','2')]
                if None in vals or sum(vals)==0:continue
                if key in combined and combined[key]!=vals:conflicts.add(key)
                combined[key]=vals
    for x in read(HERE/'actas_banda.json'):
        k=tuple(x[z] for z in ('liga','fecha','local','visita'))
        assert k in refs and [t[0] for t in refs[k]['real']]==x['marcador']
        if k in combined and x['saques']!=combined[k]:conflicts.add(k)
        combined[k]=x['saques']
    for k in conflicts:combined.pop(k,None)
    print('Saques antes y después',len(initial),len(combined),'discrepancias',len(conflicts),flush=True)
    return {i:(pos[k][0] if k in pos and g['real'] and [s[0] for s in g['real']]==pos[k][1] else None,combined.get(k))
             for i,m in enumerate(ms) if (g:=m.panel) and (k:=a.matchkey(g))}

def regression(history,x,minimum,penalty):
    if len(history)<minimum:return None
    z,y=zip(*history)
    X=np.vstack(z);Y=np.hstack(y)
    reg=penalty*np.eye(X.shape[1]);reg[0,0]=0
    return x@np.linalg.solve(X.T@X+reg,X.T@Y)

def prepare_seven(ms):
    x,prior,versions,ext,*_=p6.previous_inputs(ms)
    groups,reports=load_profiles(ms)
    xi,absence,trace=player_blocks(ms,groups,reports)
    personal=xi.copy()
    index=bulletins()
    source=source_stats(ms)
    mem=defaultdict(list)
    affected=np.full_like(absence,np.nan)
    control=np.full_like(affected[:,:,:1],np.nan)
    pastp=[];pastb=[];detail={};pred=[];replacements=[]
    for i,m in enumerate(ms):
        if not m.panel:continue
        pos,throws=source[i]
        team_avg=[];throw_mean=[]
        for w,club in enumerate(m.clubs):
            h=[(j,u) for j,u in mem[m.league,club] if ms[j].day<m.day and ms[j].week<m.week]
            val=[source[j][0][u] for j,u in h[-10:] if source[j][0] is not None]
            team_avg.append((sum(val)+150)/(len(val)+3))
            known=[source[j][1][u] for j,u in h[-10:] if source[j][1] is not None]
            throw_mean.append(sum(t-20 for t in known)/(len(known)+5))
            team=m.panel['local' if not w else 'visita']
            parts=allowed(m,team,index)
            side=trace[i][w]
            names,ids,values,swaps,changes=lineup(ms,h,groups,parts)
            if parts and h:affected[i,w,0]=affected[i,1-w,1]=swaps
            side.update(titulares=names,ids=ids,repiten=11-values[3] if values else None,
                        parteNombres=max((v[0] for v in parts),default=None),ausentes=changes)
            if values:
                personal[i,w,:5]=values[:5]
                personal[i,1-w,5:]=values[5:]
            elif swaps:
                personal[i,w,:5]=np.nan;personal[i,1-w,5:]=np.nan
            if m.score is not None:
                starters={p['name'] for p in groups[i][w].values() if p['starter']=='1'}
                for z in changes:
                    replacements.append(dict(partido=m.day,liga=m.league,jornada=m.week,equipo=team,**z,
                        titular_real=z['jugador'] in starters,entra_de_inicio=z['relevo'] in starters if z['relevo'] else None))
        delta=(team_avg[0]-team_avg[1])/10
        control[i,:,0]=[delta,-delta]
        xp=np.array([[1.,delta]])
        xb=np.column_stack([np.ones(2),[1,-1],[delta,-delta],throw_mean,throw_mean[::-1]])
        def completed(seq):
            return [(z,y) for day,l,n,z,y in seq if day<m.day and (l!=m.league or n<m.week)]
        priorp=completed(pastp)
        priorb=completed(pastb)
        pv=regression(priorp,xp,20,12)
        possession=float(np.clip(pv[0],10,90)) if pv is not None else 50+5*delta
        tv=regression(priorb,xb,24,32)
        if m.week==1:tv=None
        value={'posesion':dict(real=pos,previsto=[round(possession,1),round(100-possession,1)] if m.week>=2 else None,muestra=len(priorp)),
               'bandas':dict(real=throws,previsto=np.round(tv.clip(0),2).tolist() if tv is not None else None,muestra=len(priorb))}
        detail[m.panel['key']]=value
        if m.score is not None:
            if pos:pastp.append((m.day,m.league,m.week,xp,[pos[0]]))
            if throws:pastb.append((m.day,m.league,m.week,xb,throws))
            for w,club in enumerate(m.clubs):mem[m.league,club].append((i,w))
        pred.append(dict(fecha=m.day,jornada=m.week,liga=m.league,local=m.panel['local'],visita=m.panel['visita'],
            **{f'{col}_{which}_{k}':v[k] if v else None for col in value for which,v in value[col].items() if which!='muestra' for k in (0,1)}))
    write('extras.json',detail)
    table('reemplazos.csv',replacements)
    table('posesion_y_saques.csv',pred)
    print('Jugadores reportados y relevos',len(replacements),sum(bool(o['relevo']) for o in replacements),
        'posesión y saques reales',sum(t['posesion']['real'] is not None for t in detail.values()),len(pastb),flush=True)
    base=ext['P']
    old=np.concatenate([base,xi,absence],axis=2)
    nominal=np.concatenate([base,personal,absence,affected],axis=2)
    variants={'P':base,'XI':old,'NOM':nominal,'V2':np.concatenate([nominal,control],axis=2)}
    return x,prior,versions,variants,trace
