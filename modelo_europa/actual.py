"""Actualización de investigación privada. https://github.com/oladeeayo/open-matchday"""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
import csv, hashlib, io, json, os, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parent
FOLDERS=dict(zip("ENG_1_premier-league ESP_1_la-liga ITA_1_serie-a GER_1_bundesliga FRA_1_ligue-1 NED_1_eredivisie POR_1_primeira-liga BEL_1_pro-league TUR_1_super-lig DEN_1_superliga".split(),['Premier League','LaLiga','Serie A','Bundesliga','Ligue 1','Eredivisie','Primeira Liga','Bélgica','Süper Lig','Superliga']))
TODAY=datetime.now(timezone.utc).date()
YEAR=TODAY.year-int(TODAY.month<7)
SEASON=f'{YEAR%100:02}{(YEAR+1)%100:02}'
CACHE=ROOT/'datos'/('openmatchday_'+SEASON)
OUT=ROOT/'salida'/('temporada_'+SEASON+'.json')
BASE='https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/'
def records(b):
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
def download(task):
    folder,kind=task
    path=CACHE/(folder+'_'+kind+'.csv')
    try:
        with urllib.request.urlopen(BASE+folder+'/'+kind+'_'+SEASON+'.csv',timeout=20) as response:
            content=response.read()
        rows=records(content)
        assert rows and 'date' in rows[0]
        if kind=='results' and path.exists() and len(rows)<len(records(path.read_bytes()))-2:
            raise ValueError("Menos resultados de lo previsto")
        temp=path.with_suffix('.tmp')
        temp.write_bytes(content)
        temp.replace(path)
    except Exception as exc:
        print(folder,kind,str(exc)[:65])
def fetch():
    from copas import CUPS
    CACHE.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(download,[(f,k) for f in FOLDERS for k in ['results','fixtures','players']]+[(c,'results') for c in CUPS]))
def read(f,k,*,raw=False):
    p=CACHE/(f+'_'+k+'.csv')
    rows=records(p.read_bytes()) if p.exists() else []
    # El proveedor diario tiene preferencia cuando completa una ficha pendiente.
    if k in ('results','players'):
        for path in CACHE.glob('final_*.json'):
            d=json.loads(path.read_text(encoding='utf8'))
            if not f.startswith(d['league']+'_'):continue
            have={identity(f,r) for r in rows}
            rows.extend(r for r in d[k] if identity(f,r) not in have)
        missing=CACHE/'alineaciones.json'
        if missing.exists():
            for d in json.loads(missing.read_bytes()).values():
                if not f.startswith(d['league']+'_'):continue
                key=identity(f,d['results'][0])
                found=[r for r in rows if identity(f,r)==key]
                if k=='results':
                    for rec in found:
                        for field,val in d[k][0].items():
                            if not rec.get(field):rec[field]=val
                elif sum(r.get('starter')=='1' for r in found)!=22:
                    rows=[r for r in rows if identity(f,r)!=key]+d[k]
        if not raw:
            import actas
            return actas.reconcile(f,rows,k,CACHE,identity)
    return rows
from itertools import groupby
import numpy as np
from aprendizaje import opponents,adjusted,tune_stats,fit_stats,predict_stats
from entrenar import fit,apply,simulate,consistent,result,PACE,DOM_SD
N=100000
ALIAS={'Brondby':'Brøndby IF','Sonderjyske':'Sønderjyske Fodbold','Odense':'Odense Boldklub',
       'FC Copenhagen':'F.C. København','Viborg':'Viborg FF','Midtjylland':'FC Midtjylland',
       'Horsens':'AC Horsens','Aarhus':'AGF','Lyngby':'Lyngby Boldklub',
       'Nordsjaelland':'FC Nordsjælland','Silkeborg':'Silkeborg IF'}
def identity(f,row):
    def name(n):
        return ALIAS.get(n,n) if f.startswith("DEN_") else n
    return row['date'],name(row['home']),name(row['away'])
def values(r):
    return np.array([[int(r['ft_'+side])]+[int(r[side+'_'+k]) if r[side+'_'+k] else np.nan
                     for k in ('shots','target','corners','fouls','yellow','red','offsides','blocked_shots','saves')] for side in ('home','away')])
def roster(f):
    out=defaultdict(dict)
    for p in read(f,'players'):
        k=identity(f,p)
        team=k[1 if p['side']=='H' else 2]
        fields=['shots','sot','fouls_committed','yellow','assists','fouls_suffered']
        if all(p[a] for a in fields):
            out[k,team][p['player_id']]=(p['name'],np.array([int(p[a]) for a in fields]))
    return out
def players(history,actual,name):
    last=[m for m in history[-5:] if m]
    if not last:return []
    # Media por partido del club, incluyendo las ausencias en partidos con fichas.
    out=[]
    for pid in sorted(set().union(*last)):
        obs=[m[pid] for m in last if pid in m]
        mean=np.sum([v for _,v in obs],axis=0)/len(last)
        out.append([name,obs[-1][0],[[round(float(x),2),int(actual[pid][1][i]) if pid in actual else None] for i,x in enumerate(mean)],pid])
    return out
def features(hist,home,day,rating):
    # Cada registro contiene producción propia, concedida, localía y fecha.
    rows=np.array([r[0] for r in hist])
    old=rows[:,np.r_[0:7,13:20]]
    basic=np.r_[old.mean(0),old[-5:].mean(0)]
    venue=rows[[r[1]==home for r in hist]]
    loc=(venue.sum(0)+4*rows.mean(0))/(len(venue)+4)
    days=min((date.fromisoformat(day)-date.fromisoformat(hist[-1][2])).days,18)
    # Diferencias de creación, conversión suavizada y rendimiento ante el rival.
    own,opp=rows[:,:13],rows[:,13:]
    diff=own-opp
    profile=np.r_[diff[:,[0,1,2,3,10,11]].mean(0),diff[-5:,[0,1,2,3]].mean(0),
                  (own[:,0].sum()+4)/(own[:,2].sum()+13),(opp[:,0].sum()+4)/(opp[:,2].sum()+13),
                  days,rating]
    extras=rows[:,np.r_[7:13,20:26]]
    return np.r_[basic,extras.mean(0),extras[-5:].mean(0),loc,profile]

def vector(v,stats,i):
    side=['home','away'][i]
    possession=float(stats[side+'_possession'])
    passes=float(stats[side+'_passes'])
    accuracy=float(stats[side+'_passes_acc'])/max(passes,1)
    return np.r_[v[i],possession,passes,accuracy]

REPORT_KEYS=set()
def prepare(f):
    from contexto import Context
    context=Context(f,CACHE/'contexto.json',read(f,'players'),identity)
    lineups=roster(f)
    games={};details={};rating=defaultdict(float)
    for r in read(f,'results'):
        k=identity(f,r)
        if not f'{YEAR}-07-01'<=k[0]<=str(TODAY):continue
        v=values(r)
        if k in games and not np.array_equal(games[k][:,0],v[:,0]):raise ValueError('Marcadores incompatibles')
        if np.isfinite(v).all() and (v>=0).all():
            games[k]=v
            details[k]=r
    if not games:raise ValueError('Sin partidos completos de '+f)
    last=max(games)[0]
    future=sorted({identity(f,r) for r in read(f,'fixtures') if str(TODAY)<=r['date']<f'{YEAR+1}-07-01'
                   and identity(f,r) not in games})
    if future:
        until=str(date.fromisoformat(future[0][0])+timedelta(days=6))
        for k in future:
            if k[0]<=until:games[k]=None
    histories,apps=defaultdict(list),defaultdict(list)
    train,outputs,past=[],[],[]
    for day,keys in groupby(sorted(games),lambda k:k[0]):
        batch=list(keys)
        schedule=opponents(past,day)
        for k in batch:
            _,a,b=k
            v=games[k]
            if min(len(histories[a]),len(histories[b]))<3:continue
            first,second=features(histories[a],True,day,rating[a]),features(histories[b],False,day,rating[b])
            x1,c1=context.before(a,day)
            x2,c2=context.before(b,day)
            first,second=np.r_[first,x1,schedule[a]],np.r_[second,x2,schedule[b]]
            leagues=[int(f==l) for l in FOLDERS]
            x=np.stack([np.r_[1,leagues,first,second],np.r_[0,leagues,second,first]])
            if v is not None:train.append((day,x,v))
            if v is None or (date.fromisoformat(last)-date.fromisoformat(day)).days<=6 or (FOLDERS[f],day,a,b) in REPORT_KEYS:
                plist=players(apps[a],lineups[k,a],a)+players(apps[b],lineups[k,b],b)
                g=dict(contexto=[c1,c2],liga=FOLDERS[f],local=a,visita=b,fecha=day,real=None if v is None else v.astype(int).tolist(),
                       hasta=max(d for d,_,_ in train if d<day) if any(d<day for d,_,_ in train) else None,
                       ultimo=last,players=plist,full=True,fuente=details.get(k,{}).get('source',''))
                outputs.append((x,g))
        for k in batch:
            v=games[k]
            if v is None:continue
            a,b=k[1:]
            expected=1/(1+np.exp(np.clip(rating[b]-rating[a]-.22,-6,6)))
            change=.26*((1 if v[0,0]>v[1,0] else .5 if v[0,0]==v[1,0] else 0)-expected)
            rating[a]+=change;rating[b]-=change
            past.append((day,(a,b),v))
            context.add(k,details[k])
            pair=[vector(v,details[k],i) for i in (0,1)]
            for i,name in enumerate(k[1:]):
                histories[name].append((np.r_[pair[i],pair[1-i]],i==0,day))
                apps[name].append(lineups[k,name])
    print(f,len(train),len(outputs),last)
    return train,outputs,sum(v is not None for v in games.values())
def score_loss(mu,observed):
    """Log-loss del par de goles bajo los mismos shocks que simulate().
    Integración analítica del ritmo gamma y cuadratura del dominio normal.
    Se omiten constantes que no dependen del modelo candidato.
    """
    nodes,weights=np.polynomial.hermite.hermgauss(16)
    dom=nodes[:,None]*np.sqrt(2)*DOM_SD
    rates=mu[:,None,:]*np.exp(dom*np.array([1.,-1.])-DOM_SD**2/2)
    y=observed[:,None,:]
    logp=(y*np.log(rates)).sum(-1)-(PACE+y.sum(-1))*np.log1p(rates.sum(-1)/PACE)
    return -np.logaddexp.reduce(logp+np.log(weights/np.sqrt(np.pi)),axis=1)

def layout(x,group):
    # Las dos perspectivas tienen siempre la misma dimensión.
    p=1+len(FOLDERS)
    n=(x.shape[-1]-p)//2
    if group.startswith(('rival','duelo','balance')):return adjusted(x,group)
    if group.startswith(('ocasiones','calidad','sistema')):
        a,b=x[...,p:p+n],x[...,p+n:]
        def attack(u,defense=False):
            j=7 if defense else 0
            k=13 if defense else 0
            def strength(g,t,s):
                # Aproximación por volumen y puntería, no xG con coordenadas.
                return .38*g+.47*.32*t+.15*.11*s
            overall=strength(u[...,j],u[...,j+2],u[...,j+1])
            form=strength(u[...,14+j],u[...,16+j],u[...,15+j])
            local=strength(u[...,52+k],u[...,54+k],u[...,53+k])
            return .57*overall+.25*form+.18*local
        strength=np.stack([x[...,0],attack(a),attack(b,True),attack(b),attack(a,True),
                         a[...,91]-b[...,91],a[...,82]-b[...,82],
                         a[...,33]-b[...,33]],axis=-1)
        if group.startswith('ocasiones'):return strength
        # Calidad de las ocasiones, rotación de los titulares y estilos de juego.
        def new(u):
            return u[...,92:]
        home,away=new(a),new(b)
        if group.startswith('calidad'):
            contrasts=np.stack([home[...,0]+away[...,1],away[...,0]+home[...,1],
                                home[...,3]-away[...,3],home[...,5]-away[...,5],
                                home[...,6]-away[...,6],home[...,9]-away[...,9],
                                home[...,10]-away[...,10],home[...,11]-away[...,11]],axis=-1)
            return np.concatenate([strength,contrasts],axis=-1)
        return np.concatenate([strength,home,away],axis=-1)
    if group=='base':ind=np.arange(28)
    elif group=='forma':ind=np.r_[0:28,28:40,78:92]
    elif group=='ataque':ind=np.r_[0:4,7:11,14:18,21:25,28:34,52:56,65:69,78:92]
    else:ind=np.arange(n)
    return x[...,np.r_[0:p,p+ind,p+n+ind]]

def goal_fit(data,y,group,pen):
    target=y[:,:,:1]
    if group.endswith('-mixto'):
        # El objetivo auxiliar se calcula exclusivamente en los partidos de entrenamiento.
        rates=y[:,:,0].sum()/np.maximum(1,y[:,:,1:3].sum(axis=(0,1)))
        proxy=(y[:,:,1:3]*rates*np.array([.25,.75])).sum(-1,keepdims=True)
        target=.5*target+.5*proxy
    return fit(data,target,data.shape[-1],pen)

def tune_scores(dates,X,Y,before):
    """Ajuste en cuatro bloques temporales anteriores a las jornadas de evaluación."""
    days=np.unique(dates[dates<before])
    if len(days)<12:return [('todo',1.5)],0,[]
    grid=[(v,r) for v in ('base','ocasiones','ocasiones-mixto','calidad','calidad-mixto','sistema','sistema-mixto','todo','rival','rival-mixto','duelo','duelo-mixto','balance','balance-mixto') for r in (.12,.35,.75,1.5,3.,6.)]
    losses=np.zeros(len(grid));hits=np.zeros(len(grid));n=0
    scores=np.array([(i,j) for i in range(7) for j in range(7)])
    import math
    factorials=np.array([math.lgamma(a+1)+math.lgamma(b+1) for a,b in scores])
    for block in np.array_split(days[len(days)//2:],4):
        tr=dates<block[0]
        va=np.isin(dates,block)
        if tr.sum()<35:continue
        actual=Y[va,:,0]
        for j,(group,pen) in enumerate(grid):
            data=layout(X,group)
            model=goal_fit(data[tr],Y[tr],group,pen)
            mu=apply(model,data[va])[:,:,0]
            losses[j]+=score_loss(mu,actual).sum()
            # Aproximar el ranking por cuadratura, sin ruido de muestreo en selección.
            logprob=-score_loss(np.repeat(mu,len(scores),axis=0),np.tile(scores,(len(mu),1))).reshape(len(mu),-1)
            totals=scores.sum(1)
            correction=np.array([math.lgamma(PACE+s)-math.lgamma(PACE)-s*math.log(PACE) for s in totals])
            rank=np.argsort(-(logprob+correction-factorials),axis=1)[:,:3]
            hits[j]+=np.all(scores[rank]==actual[:,None,:],axis=2).any(1).sum()
        n+=len(actual)
    if not n:return [('todo',1.5)],0,[]
    # Mitigar la variabilidad del top 3 combinando tres ajustes con buena pérdida conjunta.
    ix=np.argsort((losses-.55*hits)/n,kind='stable')
    report=[dict(grupo=grid[i][0],pena=grid[i][1],aciertos=int(hits[i]),perdida_relativa=float((losses[i]-losses[1])/n)) for i in ix]
    # Diversificar el conjunto para no promediar solo la misma familia.
    selected={}
    for i in ix:selected.setdefault(grid[i][0].split('-')[0],grid[i])
    # Mantener al menos una rama con señales contextuales, más dos complementarias.
    best=next(v for k,v in selected.items() if k in {'calidad','sistema','todo','duelo','balance'})
    return [best]+[v for v in selected.values() if v!=best][:2],n,report

def top_scores(sim,limit=3):
    width=int(sim[:,:,0].max())+1
    codes=sim[:,0,0].astype(int)*width+sim[:,1,0]
    counts=np.bincount(codes)
    order=np.argsort(-counts,kind='stable')[:limit]
    return [dict(local=int(i//width),visita=int(i%width),veces=int(counts[i]),
                 escenario=int(np.argmax(codes==i)+1)) for i in order if counts[i]]

def matchkey(g):
    return g['liga'],g['fecha'],g['local'],g['visita']

def inputs():
    train,queries=[],[]
    total=0
    for f in FOLDERS:
        tr,q,n=prepare(f)
        train.extend(tr);queries.extend(q);total+=n
    dates=np.array([r[0] for r in train])
    X=np.stack([r[1] for r in train]);Y=np.stack([r[2] for r in train])
    return dates,X,Y,queries,total

def predict(dates,X,Y,queries,grid,stats=None,goals=None):
    import marcador
    if goals:assert all(g["fecha"]>=goals["antes_de"] for _,g in queries)
    models={}
    from calibrar import adjust
    calibration=OUT.parent/'calibracion_2627.json'
    cal=json.loads(calibration.read_bytes()) if not goals and SEASON=='2627' and calibration.exists() else None
    if stats is None:stats=tune_stats(dates,X,Y,min(g['fecha'] for _,g in queries),layout)
    for x,g in queries:
        cut=min(g['fecha'],str(TODAY+timedelta(days=1)))
        if cut not in models:
            mask=dates<cut
            if mask.sum()<35:continue
            model=fit_stats(X[mask],Y[mask],stats,layout)
            goal_models=[]
            for group,pen in grid:
                data=layout(X[mask],group)
                goal_models.append((group,goal_fit(data,Y[mask],group,pen)))
            anchor=None
            if goals:
                anchor=marcador.train(X[mask],Y[mask],*goals["spec"][:2])
            elif cal and cut>=cal['antes_de']:
                anchor=goal_fit(layout(X[mask],'base'),Y[mask],'base',.35)
            models[cut]=model,goal_models,str(max(dates[mask])),anchor
        m,gs,trained,anchor=models[cut]
        pred=predict_stats(m,x,layout)
        if goals:
            pred[:,0]=marcador.estimate(anchor,x,*goals['spec'][2:])
        else:
            pred[:,0]=np.mean([apply(gm,layout(x,group))[:,0] for group,gm in gs],axis=0)
            if anchor is not None:pred[:,0]=adjust(pred[:,0],apply(anchor,layout(x,"base"))[:,0],cal["ajuste"])
        pred=consistent(pred)
        pred[:,8]=np.minimum(pred[:,8],pred[:,1]-pred[:,2])
        pred[:,9]=pred[::-1,2]-pred[::-1,0]
        assert trained<g['fecha'] and g['hasta']<g['fecha']
        seed=int(hashlib.sha256(json.dumps([g['liga'],g['fecha'],g['local'],g['visita'],pred.tolist()]).encode()).hexdigest()[:9],16)
        yield g,pred,seed,trained

def baseline(dates,X,Y,queries,published):
    """Reproducir el modelo de 10.000 escenarios. Respetar el corte original si existe."""
    data=layout(X,'base')
    models={}
    for x,g in queries:
        cut=min(g['fecha'],str(TODAY+timedelta(days=1)))
        saved=published.get(matchkey(g))
        if saved and (g['real'] is not None or g['fecha']<=str(TODAY)):
            yield np.array(saved['estimacion'])[:,:7],int(saved['key'][1:]),saved['ajuste']
            continue
        if cut not in models:
            mask=dates<cut
            m=fit(data[mask],Y[mask,:,:7],data.shape[-1],1.5)
            m['coef'][:,0]=fit(data[mask],Y[mask,:,:1],data.shape[-1],.35)['coef'][:,0]
            models[cut]=m,str(max(dates[mask]))
        m,last=models[cut]
        pred=consistent(apply(m,layout(x,'base')))
        seed=int(hashlib.sha256(json.dumps([g['liga'],g['fecha'],g['local'],g['visita'],pred.tolist()]).encode()).hexdigest()[:9],16)
        yield pred,seed,last

def projection(pred,seed,trained,n,suffix):
    sim=simulate(pred,seed,n)
    return summarize(sim,pred,seed,trained,suffix)

def summarize(sim,pred,seed,trained,suffix):
    scores=top_scores(sim,8)
    ps=np.bincount(result(sim[:,:,0]),minlength=3)/len(sim)
    return dict(marcadores=scores[:3],alternativas=scores[3:],key=suffix+str(seed),estimacion=pred.tolist(),
                ajuste=trained,probabilidad=ps.tolist(),
                intervalo=np.quantile(sim.sum(axis=1),[.1,.9],axis=0,method="inverted_cdf").astype(int).tolist())

def save_previews(out):
    # Conservar la primera predicción, independientemente de la reestimación retrospectiva.
    file=OUT.parent/('previas_'+SEASON+'.json')
    saved=json.loads(file.read_bytes()) if file.exists() else {}
    ref=OUT.parent/'referencia_top3_20261221.json'
    sources=[json.loads(ref.read_bytes())] if SEASON=='2627' and ref.exists() else []
    if OUT.exists():sources.append(json.loads(OUT.read_bytes()))
    sources.append(out)
    for src in sources:
        for g in src['games']:
            key='|'.join(matchkey(g))
            if g['real'] is None and (key not in saved or (src is sources[0] and src.get('size')==10000)) and (src is not out or g['fecha']>str(TODAY)):
                saved[key]=dict(size=src['size'],top=g['marcadores'],fecha=src['updated'],probabilidad=g['probabilidad'])
            if src is out and g['real'] is not None and key in saved and saved[key]['fecha']<g['fecha']:
                g['previa']=saved[key]
    temp=file.with_suffix('.tmp')
    temp.write_text(json.dumps(saved,ensure_ascii=False),encoding='utf8')
    temp.replace(file)

def build(fixed=None):
    dates,X,Y,queries,total=inputs()
    import individual,sys
    player_model=individual.panel(sys.modules[__name__],queries)
    print("Datos individuales",player_model)
    cutoff=min(g['fecha'] for _,g in queries)
    import marcador
    goals=fixed['goles'] if fixed else marcador.select(dates,X,Y,cutoff,score_loss)
    if goals:grid,nval=[],goals['n']
    else:grid,nval,_=tune_scores(dates,X,Y,cutoff)
    print('Ajuste por marcador',goals or grid,'validación',nval,'antes de',cutoff)
    stats=fixed['estadisticas'] if fixed else tune_stats(dates,X,Y,cutoff,layout)
    games=[]
    ref=OUT.parent/'referencia_top3_20261221.json'
    published={matchkey(g):g for g in json.loads(ref.read_bytes())['games']} if SEASON=='2627' and ref.exists() else {}
    eligible=[q for q in queries if (dates<min(q[1]['fecha'],str(TODAY+timedelta(days=1)))).sum()>=35]
    old=baseline(dates,X,Y,eligible,published)
    for g,pred,seed,trained in predict(dates,X,Y,eligible,grid,stats,goals):
        standard,oldseed,prior=next(old)
        combined=np.column_stack([standard,pred[:,7:]])
        combined[:,8]=np.minimum(combined[:,8],combined[:,1]-combined[:,2])
        combined[:,9]=combined[::-1,2]-combined[::-1,0]
        g['base']=projection(combined,oldseed,prior,10000,'b')
        g.update(projection(pred,seed,trained,N,'g'))
        games.append(g)
    assert games and len({g["key"] for g in games})==len(games)
    print('Temporada',YEAR,'partidos completos',total,'con historial',len(dates),'programados',sum(g['real'] is None for g in games),'finalizados',sum(g['real'] is not None for g in games))
    out=dict(games=games,modelo_jugador=player_model,size=N,ajuste_marcador=dict(antes_de=cutoff,partidos=nval,goles=goals,seleccion=grid,estadisticas=stats),season=str(YEAR)+'/'+str(YEAR+1)[-2:],updated=str(TODAY),count=total)
    import estilo,seguimiento
    estilo.enrich(out,n=N,archive=True)
    estilo.freeze(out)
    import bandas,calibracion_estilo
    bandas.enrich(out)
    calibracion_estilo.enrich(out)
    save_previews(out)
    import fichas
    print('Jugadores y goles',fichas.enrich(sys.modules[__name__],out))
    import duelo
    print('Duelo',duelo.enrich(sys.modules[__name__],out))
    import copas
    print('Contexto de copas',copas.enrich(sys.modules[__name__],out))
    if out.get('coberturaCopas'):
        import previa_fuentes,hibrido
        online='--local' not in sys.argv
        if online:previa_fuentes.refresh(out)
        print('Híbrido',hibrido.enrich(out,online=online))
        hibrido.write_report(out)
        import evaluar_temporada
        print('Desde J2',evaluar_temporada.enrich(out,online=False))
        if online:hibrido.save_forecasts(out)
    seguimiento.record(sys.modules[__name__],out)
    temp=OUT.with_suffix('.tmp')
    temp.write_text(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
    temp.replace(OUT)
if __name__=='__main__':
    import sys
    if '--local' not in sys.argv:
        fetch()
        try:
            from complementos import refresh_pl
            refresh_pl()
        except Exception as exc:
            print('Se conserva el último contexto disponible',str(exc)[:80])
        if SEASON=='2627':
            try:
                from fuentes_recientes import refresh,compile_cuts
                import actual as current
                path=CACHE/'complemento_ligas.json'
                if not path.exists() or json.loads(path.read_bytes())['updated']!=str(TODAY):
                    refresh(CACHE/'cortes')
                    compile_cuts(current)
            except Exception as exc:print('Se mantienen los últimos cortes',str(exc)[:80])
        try:
            import verificar_actas
            verificar_actas.audit(refresh=True)
        except Exception as exc:
            print('Se conserva la última verificación disponible',type(exc).__name__)
    build()
