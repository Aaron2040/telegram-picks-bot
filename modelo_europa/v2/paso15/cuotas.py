"""Cuotas previas al inicio y comparación con la mediana de cierre."""
import csv,io,json,math,re,urllib.request,urllib.error
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from . import registro as r

SIGNS='1X2'
def normalize(odds):
    if not isinstance(odds,(list,tuple)) or len(odds)!=3:raise ValueError('Se requieren tres cuotas')
    if any(isinstance(q,bool) or not 1<float(q)<=100000 for q in odds):raise ValueError('Cuota decimal no válida')
    p=[1/float(q) for q in odds]
    return [x/sum(p) for x in p]

def ev(p,odds):
    return [float(o)*float(q)-1 for q,o in zip(p,odds)]

def capture(base,data,t,origin='manual'):
    odds=data['odds']
    q=normalize(odds)
    book=data['book']
    if not isinstance(book,str) or not 1<=len(book.strip())<=72 or not book.isprintable():raise ValueError('Casa inválida')
    when=r.parse(data['at'])
    if when>t or t>=r.parse(base['inicio']):
        raise ValueError('Fuera del periodo previo')
    return dict(tipo='captura',id=base['id'],emitido=r.iso(t),hora=r.iso(when),origen=origin,
                casa=book.strip(),cuotas=list(map(float,odds)),q=q)

def chosen(base):
    opts={key:base[key]['probabilidad'] for key in ('H','H_habitual','V2','V2_cal') if key in base}
    return opts

def score(p,index):
    return (-math.log(max(float(p[index]),1e-15)),
            ((p[0]-(index==0))**2+(sum(p[:2])-(index<=1))**2)/2)

def evaluate(rows,games,rule=None):
    from . import politica as pol
    rule=rule or pol.policy()
    bases=r.wide(rows);caps=pol.index(rows)
    real={r.gid(g):g for g in games if g.get('real') is not None}
    metrics={}
    for model in ('H','H_habitual','V2','V2_cal'):
        n=bet=0;net=0.;totals=[0.]*4
        for k in real.keys() & bases.keys():
            base=bases[k]
            if model not in base or not r.before(r.parse(base[model].get('emitido',base['emitido'])),base['inicio']):continue
            closing=pol.last(base,caps[k]);q=pol.market(closing)
            if not q:continue
            p=base[model]['probabilidad'];a,b=real[k]['real'];i=0 if a[0]>b[0] else 1 if a[0]==b[0] else 2
            vals=score(p,i)+score(q,i)
            totals=[x+y for x,y in zip(totals,vals)]
            n+=1
            if model=='V2_cal':
                item=pol.entry(base,caps[k],rule)
                if item:
                    bet+=1;net+=pol.settle(item,i,closing)['saldo']
        metrics[model]=dict(n=n,apuestas=bet,neto=round(net,6) if n and model=='V2_cal' else None,
            **{k:v/n if n else None for k,v in zip(('logloss','rps','loglossCuotas','rpsCuotas'),totals)})
    return metrics

def serve(game,all_games,data=None,path=r.REG):
    if not r.flags()['cuotas']:raise ValueError('Desactivado')
    k=r.gid(game)
    with r.lock(path):
        rows=r.records(path)
        base=r.wide(rows).get(k)
        if not base:raise ValueError('Sin emisión registrada')
        schedule=r.calendar()
        t=r.now()
        can=not game.get('real') and t<r.parse(base['inicio']) and schedule.get(r.ident(game))==base['inicio']
        if data is not None:
            if not can:raise ValueError('Partido cerrado')
            if not isinstance(data.get('book'),str) or not isinstance(data.get('at'),str) or 'odds' not in data:
                raise ValueError('Captura incompleta')
            row=capture(base,data,r.now())
            r.append(path,[row]);rows.append(row)
    seen=[item for item in rows if item['tipo']=='captura' and item['id']==k]
    probs=chosen(base)
    if not r.flags()['calibrar']:probs.pop('V2_cal',None)
    from . import politica as pol
    latest=pol.last(base,seen)
    # El mismo resultado validado por identidad que usa el reporte de jornada.
    lots=r.lotes()
    if lots and path==r.REG:
        resolved=json.loads((lots[-1]/'finales.json').read_bytes())
        rejected=set(json.loads((lots[-1]/'excluidos.json').read_bytes()))
        if k in rejected:latest={}
        fields=('liga','fecha','jornada','local','visita')
        all_games=[dict(zip(fields,b['partido']),real=[[resolved[bid][0]],[resolved[bid][1]]])
                   for bid,b in r.wide(rows).items() if bid in resolved and bid not in rejected]
    return dict(inicio=base['inicio'],abierto=can,modelos=probs,mercado=pol.market(latest),casas=len(latest),
                cierre=latest if t>=r.parse(base['inicio']) else None,
                capturas=[item|{'ev':{m:ev(p,item['cuotas']) for m,p in probs.items()}} for item in reversed(seen)],
                evaluacion=evaluate(rows,all_games))

def source(folder):
    def fetch(kind):
        url='https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/'+folder+'/'+kind+'_2627.csv'
        with urllib.request.urlopen(url,timeout=12) as response:
            return list(csv.DictReader(io.StringIO(response.read(4000000).decode('utf-8-sig'))))
    try:
        fixtures=fetch('odds_fixtures')
        odds=fetch('odds_1x2')
    except (OSError,ValueError,csv.Error) as e:return [],str(getattr(e,'code','error'))
    lg=r.FOLDERS[folder[:3]]
    index={(f.get('match_id'),f.get('event_id')):f for f in fixtures if f.get('event_id') and f.get('match_id')}
    result=[]
    for row in odds:
        f=index.get((row.get('match_id'),row.get('event_id')))
        if not f:continue
        try:
            key=(lg,f['date'],int(f['gw']),f['home'],f['away'])
            result.append((key,f['kickoff_utc'],dict(at=f['update_utc'],book=row['bookmaker'],odds=[row[k] for k in ('home','draw','away')])))
        except (KeyError,TypeError,ValueError):continue
    return result,'ok'

def sync():
    if not r.flags()['cuotas']:return
    games,_=r.source()
    pending={r.ident(g) for g in games if not g.get('real')}
    folders=sorted(f.name.removesuffix('_fixtures.csv') for f in (r.MOD/'datos/openmatchday_2627').glob('*_fixtures.csv')
                   if re.fullmatch('[A-Z]{3}_1_[a-z-]+_fixtures.csv',f.name) and f.name[:3] in r.FOLDERS)
    with ThreadPoolExecutor(4) as pool:responses=list(pool.map(source,folders))
    print('Disponibilidad',dict(zip(folders,[status for _,status in responses])))
    with r.lock(r.REG):
        rows=r.records()
        known={tuple(row['partido']):row for row in r.wide(rows).values()}
        def uid(o):return o['id'],o['casa'],o['hora'],tuple(o['cuotas'])
        seen={uid(o) for o in rows if o['tipo']=='captura'}
        batch=[]
        for items,status in responses:
            for key,start,data in items:
                base=known.get(key)
                if not base or key not in pending:continue
                try:
                    if r.parse(start)!=r.parse(base['inicio']):continue
                    new=capture(base,data,r.now(),'Open Matchday')
                except (ValueError,TypeError,AttributeError):continue
                if uid(new) not in seen:
                    seen.add(uid(new));batch.append(new)
        r.append(r.REG,batch)
        print('Capturas nuevas',len(batch),'partidos nuevos con precios',len({o['id'] for o in batch}))

if __name__=='__main__':sync()
