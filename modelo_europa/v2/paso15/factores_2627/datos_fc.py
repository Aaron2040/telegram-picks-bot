"""FC.1. Reconstrucción sin llamadas de red ni escritura en las entregas del panel."""
from pathlib import Path
from datetime import date
from collections import defaultdict,Counter
from hashlib import sha256
from statistics import mean
import json,sys,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
P=HERE/'privado'
S=HERE.parent/'senales_2627'
FOLDER=ROOT/'modelo_europa'
sys.path[:0]=[str(S),str(ROOT),str(FOLDER)]
from btts import ref,r
import actual,copas
from modelo_europa.v2.paso15 import capas
OM=FOLDER/'datos/openmatchday_2627'
FACTORS='OIDPTFVCM'
NAMES=['Goles','Remates','Al arco','Córners','Faltas','Amarillas','Expulsiones','Fueras de juego','Bloqueados','Paradas','Posesión','Saques de banda']
def read(p):return json.loads(p.read_bytes())
def save(p,obj):
    raw=json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    with p.open('x',encoding='utf8') as f:f.write(raw)
def verify():
    for item,h in read(P/'estado.json').items():
        if sha256((ROOT/item).read_bytes()).hexdigest()!=h:raise ValueError('Cambió una entrada '+item)
def gap(now,day):return (date.fromisoformat(now)-date.fromisoformat(day)).days
def keyraw(f,x):
    day,h,a=actual.identity(f,x)
    return actual.FOLDERS[f],day,int(x['gw']),h,a
def valid(pair):
    return isinstance(pair,(list,tuple)) and len(pair)==2 and all(isinstance(t,(float,int)) and math.isfinite(t) and t>=0 for t in pair)
def xg(f,key,score,extra,ctx):
    k='|'.join([key[1],*key[3:]])
    x=extra.get(f[:3],{}).get(k,{})
    cand=[]
    if valid(x.get('xg')) and list(score)==x.get('goals') and key[1]<x.get('day','')<='2026-12-22':
        cand.append((x['day'],x['xg']))
    y=ctx.get(f,{}).get(k,{})
    if y.get('source')=='11footy' and valid(y.get('xg')) and key[1]<='2026-11-10':
        cand.append(('2026-11-10',y['xg']))
    return min(cand) if cand else None

def validate_xi(squad):
    if len({p['player_id'] for p in squad})!=len(squad):return None
    starters=[p for p in squad if p['starter']=='1']
    if len(starters)!=11 or sum(p['position']=='G' for p in starters)!=1:return None
    if not all(p['player_id'] and str(p.get('minutes')).isdigit() for p in squad):return None
    return {p['player_id']:p for p in squad}
def lineup(h,cut):
    # El último once que se observó antes del corte es una hipótesis, no el del partido a predecir.
    if not h or not h[-1]['xi']:return None,None
    xi=h[-1]['xi']
    prev={p for p,x in xi.items() if x['starter']=='1'}
    recent=[j['xi'] for j in h if 0<gap(cut,j['d'])<=14]
    fatigue=None
    if gap(cut,h[0]['d'])>=14 and all(recent) and recent:
        fatigue=sum(min(90,int(s[p]['minutes'])) for s in recent for p in prev if p in s)/11
    if len(h)<5 or any(not j['xi'] for j in h[-5:]):return None,fatigue
    starts=Counter()
    last={}
    for i,j in enumerate(h[-5:]):
        for pid,p in j['xi'].items():
            if p['starter']=='1':
                starts[pid]+=1
                last[pid]=(i,p['position']=='G')
    ranked=sorted(starts,key=lambda p:(-starts[p],-last[p][0],p))
    usual=set([p for p in ranked if last[p][1]][:1]+[p for p in ranked if not last[p][1]][:10])
    if len(usual)!=11:return None,fatigue
    value=0.
    for pid in sorted(usual^prev):
        obs=[j['xi'][pid] for j in h if j['xi'] and pid in j['xi'] and int(j['xi'][pid]['minutes'])>0]
        if not obs or any(not str(p['shots']).isdigit() for p in obs):return None,fatigue
        mins=sum(min(90,int(p['minutes'])) for p in obs)
        if mins<90:return None,fatigue
        value+=(1 if pid in prev else -1)*sum(int(p['shots']) for p in obs)/(mins/90+2)
    return value,fatigue

def goalkeeper(h,cut):
    if not h or not h[-1]['xi']:return None
    keeper=next(pid for pid,p in h[-1]['xi'].items() if p['starter']=='1' and p['position']=='G')
    vals=[]
    for j in h:
        if not j['xg'] or j['xg'][0]>=cut:continue
        p=(j['xi'] or {}).get(keeper)
        if not p or p['position']!='G' or int(p['minutes'])<90:continue
        if not all(str(p.get(f)).isdigit() for f in ('saves','goals_conceded')):continue
        a=j['b']
        if j['own'] is None:continue
        goals=int(p['goals_conceded'])
        if goals!=a[0] or int(p['saves'])+goals-j['own']!=a[2]:continue
        vals.append(j['xg'][1][1-j['i']]-(goals-j['own']))
    return sum(vals)/(len(vals)+5) if len(vals)>=2 else None

def moments(h,cut):
    xi,fatigue=lineup(h,cut)
    f=dict(I=xi,F=fatigue,P=goalkeeper(h,cut))
    for i,side in enumerate(('a','b')):
        quality=[(j['xg'][1][j['i']^i],j[side][1]) for j in h if j['xg'] and j['xg'][0]<cut and j[side][1]>0]
        f['O'+side]=(sum(g for g,s in quality)+3.15)/(30+sum(s for g,s in quality)) if len(quality)>=2 else None
        shots=[(j[side][8],j[side][1]) for j in h if 0<=j[side][8]<=j[side][1] and j[side][1]>0]
        f['D'+side]=sum(b for b,s in shots)/sum(s for b,s in shots) if len(shots)>=2 else None
        crosses=[j['wide'][j['i']^i] for j in h if j['wide']]
        f['T'+side]=100*sum(c for c,p in crosses)/sum(p for c,p in crosses) if len(crosses)>=2 else None
    diff=[j['m'] for j in h if j['m'] is not None]
    f['M']=mean(diff) if len(diff)>=2 else None
    return f

def controls(past,league,day,week,clubs,travel):
    pts=Counter();by=defaultdict(list)
    for (lg,d,w,h,a),sides in past:
        if lg!=league or d>=day or w>=week:continue
        for club,j in zip((h,a),sides):
            by[club].append(j)
            pts[club]+=3 if j['a'][0]>j['b'][0] else int(j['a'][0]==j['b'][0])
    a,b=[moments(by[club],day) for club in clubs]
    features={}
    for key in 'ODT':
        vals=[(x[key+'a'],y[key+'b']) for x,y in ((a,b),(b,a))]
        if all(None not in pair for pair in vals):features[key]=[math.sqrt(x*y) for x,y in vals]
    for key in 'IPF':
        if a[key] is not None and b[key] is not None:
            features[key]=[b[key],a[key]] if key=='P' else [a[key],b[key]]
    if min(len(by[t]) for t in clubs)>=5:
        features['C']=[sum(0<=pts[op]-pts[club]<=2 for op in pts if op!=club)/(len(pts)-1) for club in clubs]
    if a['M'] is not None and b['M'] is not None:
        features['M']=[a['M']-b['M'],b['M']-a['M']]
    if travel and day>travel[0][0]:
        last=[t for d,t in travel if d<day and gap(day,d)<=7]
        diff=last.count(clubs[0])-last.count(clubs[1])
        features['V']=[diff,-diff]
    return features

def cup_away(clubs):
    aliases=copas.aliases(clubs)
    days=set()
    for name in copas.CUPS:
        if not name.startswith('UEFA'):continue
        for x in actual.records((OM/(name+'_results.csv')).read_bytes()):
            if not all(x.get('ft_'+k,'').isdigit() for k in ('home','away')):continue
            dest=aliases.get(copas.norm(x['away']))
            if dest:days.add((x['date'],dest))
    return sorted(days)
def load_raw(games):
    indexes={(lg,d,h,a):w for lg,d,w,h,a in map(r.ident,games)}
    assert len(indexes)==len(games)
    def getkey(f,x):
        d,h,a=actual.identity(f,x)
        lg=actual.FOLDERS[f];w=indexes.get((lg,d,h,a))
        if w is None or (x.get("gw") and int(x["gw"])!=w):return None
        return (lg,d,w,h,a)

    team={};squads=defaultdict(lambda:[[],[]])
    for f in actual.FOLDERS:
        for x in actual.read(f,'players'):
            k=getkey(f,x)
            if k and x.get('side') in ('H','A'):squads[k][int(x['side']=='A')].append(x)
        for row in actual.read(f,'results'):
            k=getkey(f,row)
            if not k or not row.get('ft_home') or not row.get('ft_away'):continue
            if k in team:
                old=team[k]
                if [old[s] for s in ('ft_home','ft_away')]!=[row[s] for s in ('ft_home','ft_away')]:
                    raise ValueError('Resultado duplicado contradictorio')
                if width(old) and width(row) and width(old)!=width(row):raise ValueError('Centros incompatibles')
                if not width(row):continue
            team[k]=row
    return team,squads
def width(row):
    if not row:return None
    try:
        pairs=[(int(row[p+'_crosses_acc']),int(row[p+'_passes'])) for p in ['home','away']]
        if all(0<=a<=p and p>0 for a,p in pairs):return pairs
    except (ValueError,TypeError,KeyError):pass
    return None

def build():
    verify()
    fixed=ROOT/read(ref.PRIV/'corte.json')['dir']
    v=read(fixed/'v2.json'); s=read(fixed/'temporada_2627.json')
    games=sorted([g for g in s['games']+s['historial'] if g.get('real')],key=lambda g:g['fecha'])
    travel=cup_away({t for g in games for t in [g['local'],g['visita']]})
    xgm=read(OM/'complemento_ligas.json')['xg'];ctx=read(OM/'contexto.json')['matches']
    lookup={lg:f for f,lg in actual.FOLDERS.items()}
    rows=read(S/'privado/muestra.json')
    base={x['id']:x for x in rows}
    assert len(base)==len(rows)==1320
    team,squads=load_raw(games)
    prices=ref.ext()
    panel=[];past=[];counts=Counter()
    for g in games:
        key=r.ident(g)
        lg,d,w,h,a=key
        k=g['key'];y=tuple(t[0] for t in g['real'])
        fresh=None
        if w>=2:
            old=base[r.gid(g)]
            u=v['juegos'][k]
            assert r.ident(u)==key and list(y)==old['y'] and u['hasta']<u['corte']<=d
            assert old['base']['mu']==[t[0] for t in u['estimacion']]
            assert old['base']['p']==capas.calibrated(u['probabilidad'])
            features=controls(past,lg,u['corte'],w,(h,a),travel)
            est=[list(t) for t in u['estimacion']]
            real=[list(t) for t in g['real']]
            ext=v['extras'][k]
            assert r.ident(ext)==key
            for stat in ('posesion','bandas'):
                x=ext[stat]
                for ts,field in [(est,'previsto'),(real,'real')]:
                    for i in (0,1):ts[i].append(x[field][i] if valid(x.get(field)) else None)
            panel.append(dict(id=old['id'],lg=lg,day=d,w=w,cut=u['corte'],base=old['base'],prior=est,actual=real,features=features))
            counts.update(features.keys())
            # Estas cuotas pasan al historial únicamente después de construir el ejemplo.
            gy,q,_=prices.get((lg,d,ref.normalize(h),ref.normalize(a)),(None,None,0))
            if q is not None and gy==y:
                delta=q-old['base']['p']
                fresh=[float(3*delta[2*i]+delta[1]) for i in range(2)]
        x=xg(lookup[lg],key,y,xgm,ctx)
        row=team.get(key)
        if row and tuple(int(row[t]) for t in ['ft_home','ft_away'])!=y:raise ValueError('Identidad')
        sides=[dict(d=d,a=g['real'][i],b=g['real'][1-i],wide=width(row),i=i,xg=x,
                    own=(g.get('autogoles') or [None,None])[i],xi=validate_xi(squads[key][i]),
                    m=fresh[i] if fresh is not None else None) for i in range(2)]
        past.append((key,sides))
    assert len(panel)==1320 and len({t['id'] for t in panel})==1320
    verify()
    save(P/'entradas.json',panel)
    print('Cobertura previa a entrenar',dict(counts),'Desplazamientos de UEFA',len(travel),'Participantes',len(set(t for d,t in travel)))
if __name__=='__main__':build()
