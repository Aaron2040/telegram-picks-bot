"""Construye la muestra predefinida sin tocar archivos de producción."""
import csv, json, math, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from btts import ROOT, HERE, identity, ref, r
from cobertura import read_csv, LEAGUES
PRIV=HERE/'privado'

def binary(yes,no):
    try:a,b=float(yes),float(no)
    except (TypeError,ValueError):return None
    if not(1<a<=100000 and 1<b<=100000):return None
    return b/(a+b)

def prices(row):
    a=binary(row.get('B365>2.5'),row.get('B365<2.5'))
    h=binary(row.get('B365AHH'),row.get('B365AHA'))
    try:line=float(row.get('AHh'))
    except (TypeError,ValueError):line=None
    out={}
    if a is not None:out['M2.5']=[a,2.5]
    if h is not None and line is not None and math.isfinite(line) and (4*line).is_integer() and abs(line)<20:
        out['MAH']=[h,line]
    return out

def lines():
    output={}
    for code,lg in LEAGUES.items():
        if code=='DNK':continue
        alias=ref.read(HERE.parent/'historicos/alias.json')[code]
        additions=ref.read(HERE.parent/'mercado_2627/clubes.json').get(code,{})
        for x in read_csv(ref.PRIV/(code+'.csv')):
            def team(n):
                name=x[n].strip()
                return alias.get(name,ref.normalize(additions.get(name,name)))
            key=(lg,datetime.strptime(x['Date'],'%d/%m/%Y').date().isoformat(),team('HomeTeam'),team('AwayTeam'))
            if key in output:raise ValueError('Partido repetido')
            output[key]=prices(x)
    return output

def matchkey(folder,row):
    d,h,a=identity(folder,row)
    return r.FOLDERS[folder[:3]],d,int(row['gw']),h,a

def stats():
    folder=r.MOD/'datos/openmatchday_2627'
    shots=defaultdict(lambda:defaultdict(Counter))
    incomplete=set()
    halves={}
    for p in sorted(folder.glob('*_1_*_players.csv')):
        f=p.name[:-len('_players.csv')]
        if f[:3] not in r.FOLDERS:continue
        for x in read_csv(p):
            k=matchkey(f,x)
            if not x.get('minutes','').isdigit() or int(x['minutes'])<1:continue
            if not x.get('player_id') or x['side'] not in ('H','A') or not x['shots'].isdigit():
                incomplete.add(k)
                continue
            shots[k][x['side']][x['player_id']]+=int(x['shots'])
        for x in read_csv(folder/(f+'_results.csv')):
            try:
                k=matchkey(f,x)
                ft=(int(x['ft_home']),int(x['ft_away']))
                ht=(int(x['ht_home']),int(x['ht_away']))
            except (ValueError,KeyError,TypeError):continue
            if all(0<=a<=b for a,b in zip(ht,ft)):halves[k]=(ft,ht)
    return shots,incomplete,halves

def features(history,lg,clubs,day,week):
    previous=[history[lg,c] for c in clubs]
    f1=[];f2=[];used=[]
    for past in previous:
        players=Counter()
        count=0
        split=[]
        for d,w,s,delta in past:
            if d>=day or w>=week:continue
            if s is not None:
                players.update(s)
                count+=1
            if delta is not None:split.append(delta)
            if s is not None or delta is not None:used.append(d)
        n=sum(players.values())
        f1.append(sum(t*(t-1) for t in players.values())/(n*(n-1)) if count>=2 and n>=2 else None)
        f2.append(sum(split)/(5+len(split)) if len(split)>=2 else None)
    out={}
    if None not in f1:out['F1']=f1
    if None not in f2:out['F2']=[f2[0]-f2[1],f2[1]-f2[0]]
    return out,max(used,default=None)

def build():
    paired,flags=ref.pairs()
    source={r.ident(x['row']):x for x in paired}
    fixed=ref.verify_source()
    season=ref.read(fixed/'temporada_2627.json')
    info=ref.read(PRIV/'btts.json')
    both={tuple(x['key']):x for x in info}
    assert len(both)==len(info)
    ft=lines()
    shots,bad,halves=stats()
    past=defaultdict(list)
    examples=[]
    total=Counter()
    games=sorted((x for x in season['games']+season['historial'] if x.get('real')),key=lambda x:x['fecha'])
    for g in games:
        key=r.ident(g)
        lg,d,w,h,a=key
        y=tuple(int(row[0]) for row in g['real'])
        if key in source:
            item=source[key]
            row=item['row']
            assert item['final']==y and row['hasta']<row['corte']<=d
            offers={}
            if not item['motivo']:
                offers=ft[lg,d,ref.normalize(h),ref.normalize(a)].copy()
            if key in both:
                snap=both[key]
                assert snap['utc'][:10]<d and r.parse(snap['update'])<=r.parse(snap['utc'])<r.parse(snap['kick'])
                assert snap['books']>=2 and 0<snap['prob']<1
                offers['MAM']=[snap['prob'],None]
            xs,last=features(past,lg,(h,a),row['corte'],w)
            base=dict(p=ref.c.signs(row,flags),mu=ref.c.goal_rates(row,1).tolist(),
                      top=[[t['local'],t['visita']] for t in row['marcadores'][:3]])
            examples.append(dict(id=r.gid(g),day=d,w=w,lg=lg,base=base,offers=offers,features=xs,latest=last,y=y))
            total.update(offers.keys());total.update(xs.keys())
        ht=halves[key][1] if key in halves and halves[key][0]==y else None
        for i,club in enumerate((h,a)):
            side=shots.get(key,{}).get('HA'[i])
            use=side if key not in bad and side and sum(side.values())==g['real'][i][1] else None
            delta=y[i]-y[1-i]-2*(ht[i]-ht[1-i]) if ht else None
            past[lg,club].append((d,w,use,delta))
    assert len(examples)==len(source)==1320
    print('Cobertura',dict(total),'cruce',sum(len(x['offers'])==3 for x in examples))
    print('Hándicap',Counter(x['offers']['MAH'][1]%1 for x in examples if 'MAH' in x['offers']))
    with (PRIV/'muestra.json').open('x',encoding='utf8') as f:json.dump(examples,f,ensure_ascii=False,allow_nan=False)
if __name__=='__main__':build()
