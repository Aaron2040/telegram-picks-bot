"""Calibración retrospectiva de Estilo y once sin usar el desenlace del partido objetivo.
Ejecutar con el paquete de jornadas activo. No modifica el panel ni sus predicciones.
"""
from pathlib import Path
from collections import defaultdict
import csv,json,math
import numpy as np
import actual as a
from entrenar import simulate_style
from jornadas import STATS

WIDTH=26
H,V=np.divmod(np.arange(WIDTH**2),WIDTH)
SIGN=np.where(H>V,0,np.where(H==V,1,2))
TOTAL=H+V
BOTH=((H>0)&(V>0)).astype(int)
NAMES=['Estilo y once','Signo','Marcador','Cruce de estilos','Rachas','Mezcla progresiva']
OUT=a.OUT.parent/('calibracion_'+a.SEASON)
def normalize(values):
    return values/values.sum(axis=-1,keepdims=True)

def run_length(flags):
    return next((i for i,v in enumerate(flags[::-1]) if not v),len(flags))

def streaks(g,games):
    history=sorted((m for m in games if m['real'] is not None and m['liga']==g['liga']
       and m['jornada']<g['jornada'] and m['fecha']<g['fecha']),key=lambda m:m['fecha'])
    vectors=[]
    info=[]
    for side,club in enumerate([g['local'],g['visita']]):
        past=[m['real'][::1 if m['local']==club else -1] for m in history if club in (m['local'],m['visita'])]
        data=np.asarray(past,float).reshape(-1,2,10)
        gf,ga=data[:,0,0],data[:,1,0]
        loss=run_length(gf<ga)
        dry=run_length(gf==0)
        wins=run_length(gf>ga)
        unbeaten=run_length(gf>=ga)
        line=g.get('estilo',g)['contexto'][side].get('formation') or ''
        lines=[int(k) for k in line.split('-') if k.isdigit()]
        blocks=[lines[0]-4,lines[-1]-2] if len(lines)>=3 and sum(lines)==10 else [0,0]
        def form(start):
            # Volumen, calidad y acierto recientes frente a su propia temporada.
            recent=data[-start:,0,:3].sum(0)
            return np.array([(recent[1]+24)/(min(start,len(data))+2)/4,
                (recent[2]+8)/(min(start,len(data))+2)/2,
                (recent[2]+4)/(recent[1]+12)*6,(recent[0]+2)/(recent[2]+7)*6])
        delta=(form(3)-form(len(data)))
        vector=np.r_[min(loss,5)/2,loss>=5,min(dry,4)/2,dry>=2,
           min(wins,5)/2,min(unbeaten,6)/3,delta,delta[1]*(dry>=2),delta[3]*(loss>=2),blocks]
        vectors.append(vector)
        info.append(dict(derrotas=loss,sin_marcar=dry,victorias=wins,invicto=unbeaten,previos=len(past)))
    return np.r_[vectors[0],vectors[1]],info

def inputs(g):
    p=g.get('estilo',g)
    assert p['hasta']<g['fecha']
    def side(c):
        def centered(k,avg,sd):
            return (c[k]-avg)/sd if c.get(k) is not None else 0
        return [centered(k,avg,sd) for k,avg,sd in (
          ('possession',50,10),('pace',3,1.5),('accuracy',80,10),('crosses',4,2.5),
          ('rotacion',.35,.25),('retained',8,2),('xg',1.5,.7),('xga',1.5,.7))]
    x=np.array([side(c) for c in p['contexto']])
    mean=np.array(p['estimacion'])
    # Conservar la identidad local y visitante y los cruces de ataque y defensa.
    match=np.r_[x.ravel(),(mean[:,0]-1.5)/.6,
        (mean[:,1]-12)/3,x[:,0]*x[::-1,1],x[:,3]*x[::-1,0]].clip(-3,3)
    return match,mean,np.array(p['frecuentes'])

def sims(g,n):
    p=g.get('estilo',g)
    raw=simulate_style(p['mezcla'],int(p['key'][1:]),n,goals_only=True)[:,:,0]
    if raw.max()>=WIDTH:raise ValueError('Revisar la amplitud de la matriz de goles')
    hist=np.bincount(raw[:,0]*WIDTH+raw[:,1],minlength=WIDTH**2)
    top=a.top_scores(raw[:,:,None],8)
    if top!=p['marcadores']+p['alternativas']:raise ValueError('No se reprodujo el pronóstico')
    return hist/n

def sign_dist(p):
    return np.stack([p[:,SIGN==i].sum(1) for i in range(3)],axis=1)

def posterior(p,previous,actual,x,features):
    # Actualizar la razón observado/esperado con contracción hacia 1.
    # La corrección de estados raros está acotada y no crea desenlaces sin soporte.
    if not len(previous):
        return np.tile(p,(5,1)),np.array([])
    distance=np.mean((features-x)**2,axis=1)
    sim=np.exp(-distance/1.3)
    def ratio(categories,weights,prior):
        expected=weights@previous
        observed=np.bincount(categories[actual],weights=weights,minlength=int(categories.max())+1)
        predicted=np.bincount(categories,weights=expected)
        return ((observed+prior)/(predicted+prior))[categories].clip(.55,1.85)
    uniform=np.ones(len(sim))
    side=ratio(SIGN,uniform,14)
    exact=ratio(np.arange(len(p)),uniform,9)
    style=ratio(SIGN,sim,7)**.65*ratio(TOTAL,sim,6)**.55*ratio(BOTH,sim,8)**.4*ratio(np.arange(len(p)),sim,5)**.45
    # Tilt del marcador mediante errores anteriores del ataque y la defensa.
    # Sin imponer que una racha deba terminar en la jornada siguiente.
    trend=features[:,-28:]
    train=np.vstack([trend,np.roll(trend,14,axis=1)])
    exp=np.r_[previous@H,previous@V]
    residual=np.r_[H[actual],V[actual]]-exp
    coeff=np.linalg.solve((train.T*np.maximum(.2,exp))@train+110*np.eye(28),train.T@residual)
    tilt=np.clip(np.array([x[-28:],np.roll(x[-28:],14)])@coeff,-.3,.3)
    streak=np.exp(tilt[0]*H+tilt[1]*V)
    return normalize(np.stack([p,p*side,p*exact,p*style,p*streak])),sim

def mix_weights(loss):
    if not len(loss):return np.array([.32,.13,.15,.20,.20])
    # Las ponderaciones solo dependen del error de pronósticos anteriores de la misma liga.
    logits=np.log([.32,.13,.15,.20,.20])-.32*np.sum(loss,axis=0)
    return normalize(np.exp(logits-logits.max()))

def stats(mu,freq,previous,target,weights,loss):
    # Regularizar los cambios en los conteos. Elegir el estimador por indicador
    # según su exactitud y distancia del resultado en cortes ya conocidos.
    if len(previous):
        res=np.sum((target-previous)*weights[:,None,None],axis=0)/(weights.sum()+27)
        res=np.clip(res,-.6,.6)
    else:res=0.
    choices=np.array([np.floor(mu+.5),freq,np.floor(np.maximum(0,mu+res)+.5)],int)
    k=np.argmin(np.sum(loss,axis=0)+np.array([1.,.5,1.5])[:,None],axis=0)
    adjusted=choices[k,:,np.arange(mu.shape[1])].T.copy()
    adjusted[:,2]=np.minimum(adjusted[:,1],adjusted[:,2])
    adjusted[:,0]=np.minimum(adjusted[:,2],adjusted[:,0])
    adjusted[:,8]=np.minimum(adjusted[:,8],adjusted[:,1]-adjusted[:,2])
    adjusted[:,9]=adjusted[::-1,2]-adjusted[::-1,0]
    return choices,adjusted

def predict(pool,game,x,mu,freq,prob):
    ids=[i for i,r in enumerate(pool) if r['week']<game['week'] and r['day']<game['day']]
    prior=[pool[i] for i in ids]
    def array(k):return np.array([entry[k] for entry in prior])
    rates,w=posterior(prob,array('prob'),array('score'),x,array('features'))
    weights=mix_weights(array('loss'))
    all_probs=np.vstack((rates,weights@rates))
    choices,counts=stats(mu,freq,array('mu'),array('y'),w,array('stat_loss'))
    signs=sign_dist(all_probs)
    top=np.argsort(-all_probs,axis=1,kind='stable')[:,:8]
    return dict(p=all_probs,signs=signs,top=top,weights=weights,counts=counts,choices=choices,
        cutoff=max((r['day'] for r in prior),default=None),n=len(prior))

def walk(group,n):
    pool=[]
    reports=[]
    for g in sorted(group,key=lambda g:(g['jornada'],g['fecha'],g['local'])):
        if g.get('sinPrevia'):continue
        league,day,home,away=a.matchkey(g)
        x,mu,freq=inputs(g)
        momentum,runs=streaks(g,group)
        x=np.r_[x,momentum].clip(-3,3)
        p=sims(g,n)
        game=dict(week=g['jornada'],day=day)
        result=predict(pool,game,x,mu,freq,p)
        top=result['top']
        signs=result['signs']
        report=dict(rachas=runs,masas=np.take_along_axis(result['p'],top,axis=1).round(7).tolist(),liga=league,fecha=day,jornada=g['jornada'],local=home,visita=away,
            anteriores=result['n'],ultimo=result['cutoff'],pesos=result['weights'].round(6).tolist(),
            marcadores=[[[int(H[i]),int(V[i])] for i in items] for items in top],
            probabilidad=signs.round(6).tolist(),conteos=result['counts'].tolist(),
            media=np.floor(mu+.5).astype(int).tolist(),frecuentes=freq.tolist())
        # Evaluar solo después de congelar las distribuciones y los conteos.
        if g['real'] is not None:
            y=np.array(g['real'])
            assert y[:,0].max()<WIDTH
            score=int(y[0,0]*WIDTH+y[1,0])
            err=abs(result['choices']-y)
            stat_loss=((err!=0)+.20*err/np.sqrt(np.maximum(mu,1))).mean(axis=1)
            log=-np.log(result['p'][:,score].clip(1e-8))
            pool.append(dict(**game,score=score,features=x,mu=mu,y=y,prob=p,loss=log[:-1],stat_loss=stat_loss))
            report.update(real=g['real'],signo=int(SIGN[score]),log=log.tolist(),
                rango=[list(t).index(score)+1 if score in t else 0 for t in top])
        reports.append(report)
    return reports

def summary(rows):
    sign=np.array([r['signo'] for r in rows])
    proba=np.array([r['probabilidad'] for r in rows])
    ranks=np.array([r['rango'] for r in rows])
    correct=np.eye(3)[sign]
    score={}
    for i,name in enumerate(NAMES):
        chosen=proba[:,i].argmax(1)
        hit=lambda k:int(((ranks[:,i]>0)&(ranks[:,i]<=k)).sum())
        score[name]=dict(top1=hit(1),top3=hit(3),top8=hit(8),signo=int((chosen==sign).sum()),
            empates=int((chosen==1).sum()),empates_correctos=int(((chosen==1)&(sign==1)).sum()),
            brier=round(float(np.mean(np.sum((proba[:,i]-correct)**2,axis=1))),6),
            log=round(float(np.mean([r['log'][i] for r in rows])),6),
            uno_uno=sum(r['marcadores'][i][0]==[1,1] for r in rows))
    target=np.array([r['real'] for r in rows])
    counts={}
    for k in ('media','frecuentes','conteos'):
        errors=abs(np.array([r[k] for r in rows])-target)
        counts[k]=dict(hits=(errors==0).sum((0,1)).tolist(),mae=errors.mean((0,1)).round(4).tolist())
    return dict(n=len(rows),empates=int((sign==1).sum()),perfiles=score,estadisticas=counts)

def enrich(snapshot):
    groups=defaultdict(list)
    for g in snapshot['games']+snapshot['historial']:
        if g.get('sinPrevia') or g.get('mezcla') or g.get('estilo'):
            groups[g['liga']].append(g)
    records=[]
    for league,group in groups.items():
        records.extend(walk(group,snapshot['size']))
        print(league,len(group),flush=True)
    completed=[r for r in records if 'real' in r]
    through=[r for r in completed if r['jornada']<=16]
    periods={'J2 a J16':through,'Todas':completed,'Desde J13':[r for r in completed if r['jornada']>=13]}
    for league in groups:periods[league]=[r for r in completed if r['liga']==league]
    metrics={s:summary(group) for s,group in periods.items() if group}
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=OUT/'previas.json'
    predictions=json.loads(frozen.read_bytes()) if frozen.exists() else {}
    for r in records:
        if 'real' not in r and r['fecha']>str(a.TODAY):
            key='|'.join(a.matchkey(r))
            predictions.setdefault(key,dict(r,corte=str(a.TODAY)))
    def write(file,data):
        temp=file.with_suffix('.tmp')
        temp.write_text(json.dumps(data,allow_nan=False,ensure_ascii=False),encoding='utf-8')
        temp.replace(file)
    write(frozen,predictions)
    write(OUT/'medidas.json',dict(acciones=STATS,muestras=metrics))
    write(OUT/'pronosticos.json',dict(perfiles=NAMES,partidos=records))
    with (OUT/'ronda.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file,delimiter=';')
        writer.writerow(['Liga','Jornada','Fecha','Local','Visita','Último error disponible','N previos','Resultado real','Puesto anterior','Puesto recalibrado','Ocho opciones recalibradas','1X2 · local','1X2 · empate','1X2 · visita'])
        for r in completed:
            writer.writerow([r['liga'],r['jornada'],r['fecha'],r['local'],r['visita'],r['ultimo'],r['anteriores'],
             '%d–%d'%(r['real'][0][0],r['real'][1][0]),r['rango'][0] or 'Fuera',r['rango'][-1] or 'Fuera',
             ' / '.join('%d–%d'%tuple(p) for p in r['marcadores'][-1]),*r['probabilidad'][-1]])
    # Solo se exponen magnitudes prepartido. Las etiquetas y pérdidas se conservan aparte.
    index={a.matchkey(r):r for r in records}
    for g in snapshot['games']+snapshot['historial']:
        r=index.get(a.matchkey(g))
        if r:
            g['forma']=dict(rachas=r['rachas'],ajustes=r['anteriores'],conteos=r['conteos'],
              comparacion=[dict(perfil=NAMES[i],marcadores=r['marcadores'][i][:3],
                         pesos=r['masas'][i][:3],signo=r['probabilidad'][i]) for i in (0,3,4,5)])
    snapshot['evaluacion_rachas']=metrics.get('Todas')
    return metrics

def main():
    import bandas
    snapshot=json.loads(a.OUT.read_bytes())
    metrics=enrich(snapshot)
    print(metrics['J2 a J16']['perfiles'])
    print(bandas.enrich(snapshot))
    (OUT/a.OUT.name).write_text(json.dumps(snapshot,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')

if __name__=='__main__':main()
