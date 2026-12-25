"""Entrenamiento pareado sobre la instantánea J2. Solo escribe en paso13/resultados."""
import os,sys,math,re,json,csv
from pathlib import Path
from collections import defaultdict,Counter
from datetime import date
from concurrent.futures import ThreadPoolExecutor
import numpy as np
BASE=Path(__file__).resolve().parent
OUT=BASE/'resultados'
OUT.mkdir(exist_ok=True)
ROOT=BASE.parents[2]
MOD=ROOT/'modelo_europa'
sys.path[:0]=[str(BASE.parent/'paso12'),str(MOD),str(ROOT)]
from ajuste_conjunto import data,read,distribution,SIGN,SIZE,day
from modelo_europa.v2.goles_zip import Modelo,PESO_V2,RIDGE,PRIOR_NUEVO,MEDIA_VIDA,VENTANA,PESO_REMATES
from modelo_europa.previa_sim import goal_sample
import copas,actual
CUPS={'champions':'UEFA_1_champions-league','europa':'UEFA_1_europa-league','conference':'UEFA_1_conference-league'}
def save(name,x):
    (OUT/name).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,default=lambda a:a.tolist()),encoding='utf8')
def inputs(snapshot=None):
    if snapshot is None:
        ms,all_games,n,_,vs,hs=data()
        games=all_games[:n]
        assert n==1320 and len({m.panel['key'] for m in games})==n
        assert all(m.score is not None and m.week>=2 and m.day==v['corte'] and
                   max(h['hasta'],v['hasta'])<m.day for m,v,h in zip(games,vs,hs))
    else:
        # En producción solo se necesita el historial previo al cierre y las medias J2.
        ms,panel=snapshot
        games=sorted((m for m in ms if m.panel and m.score is not None and m.week>=2),
                     key=lambda m:(m.day,m.league,m.clubs))
        n=len(games)
        hs=[m.panel['movil'] for m in games]
        vs=[]
        if len({m.key for m in games})!=n or any(h['hasta']>=g.day for g,h in zip(games,hs)):
            raise ValueError('Historial J2 incompatible')
    ids=dict(re.findall(r'"([^"]+)": \[(\d+),',(ROOT/'webapp/lab/clubes.js').read_text(encoding='utf8')))
    assert len(set(ids.values()))==len(ids)==180
    reverse={v:k for k,v in ids.items()}
    if snapshot is None:panel=read(MOD/'internacional/salida/panel.json')
    finished=[g for k in CUPS for g in panel['copas'][k]['partidos'] if g['goles'] is not None]
    assert len({g['id'] for g in finished})==len(finished)
    # Nombres del archivo de liga y del motor V2. El identificador UEFA no depende del texto mostrado.
    keys={}
    for m in ms:
        if m.panel:
            for key,attr in zip(m.clubs,('local','visita')):
                club=ids[m.panel[attr]]
                assert keys.setdefault(club,key)==key
    events=[]
    for g in sorted(finished,key=lambda t:(t['fecha'],t['id'])):
        assert g['liga'] in CUPS
        name=tuple(reverse.get(k,'uefa:'+k) for k in g['ids'])
        stats=g.get('stats')
        pair=np.array([[g['goles'][i]]+(stats[i][:4] if stats else [np.nan]*4) for i in (0,1)],float)
        events.append(dict(names=name,keys=tuple(keys.get(k,'uefa:'+k) for k in g['ids']),stats=pair,
                      d=g['fecha'],cup=CUPS[g['liga']],id=g['id'],wk=g['jornada']))
    old,counts,conflicts=copas.read_cups(actual,[m.panel for m in ms if m.panel])
    national={t:[m for m in hist if not m[1].startswith('UEFA')] for t,hist in old.items()}
    full=defaultdict(list,{k:v.copy() for k,v in national.items()})
    for r in events:
        for i,t in enumerate(r['names']):
            full[t].append((r['d'],r['cup'],r['names'][1-i],r['stats'][[i,1-i]]))
    for v in full.values():v.sort(key=lambda r:r[0])
    audit=dict(corte=max(m.day for m in games),ligas=Counter(m.league for m in games),j2=n,
      anterior=counts,conflictos=conflicts,uefa=Counter(r['cup'] for r in events),
      participantes=len(set(k for r in events for k in r['names'])&set(ids)),
      conClubNacional=sum(any(k in ids for k in r['names']) for r in events),
      anteriores=sum(m[1].startswith('UEFA') for hist in old.values() for m in hist),actuales=sum(k in ids for r in events for k in r['names']))
    print(audit,flush=True);save('muestra.json',audit)
    return ms,games,vs[:n],hs[:n],national,old,full,events

def train_h(games,base,history,events,export_final=False):
    # Rama de goles del Híbrido J2. Mismos cortes, vector de copas, escala, peso temporal y penalización.
    # Las filas UEFA aprenden el efecto del esfuerzo y la forma en copa sobre el siguiente partido.
    # Descontamos la media local y visitante hasta la víspera, sin usar resultados de liga del objetivo.
    rows=[(m.day,m.league,m.week,(m.panel['local'],m.panel['visita']),m.score,mu) for m,mu in zip(games,base)]
    bycup=defaultdict(list)
    for g in events:
        bycup[g['cup']].append(g)
    for g in events:
        past=[r['stats'][:,0] for r in bycup[g['cup']] if r['d']<g['d']]
        prior=(np.sum(past,axis=0)+8*np.array([1.51,1.23]))/(len(past)+8)
        rows.append((g['d'],g['cup'],g['wk'],g['names'],g['stats'][:,0],prior))
    x=[];y=[]
    for d,lg,w,pair,score,mu in rows:
        features,_=copas.build_row(dict(fecha=d,local=pair[0],visita=pair[1]),history)
        x.append(features[:,0,:])
        y.append(np.clip((np.array(score)-mu)/copas.SCALE[0],-2,2))
    X=np.array(x);Y=np.array(y)
    datearr=np.array([day(r[0]) for r in rows])
    league=np.array([r[1] for r in rows])
    week=np.array([r[2] for r in rows])
    result=base.copy();params={}
    for i,m in enumerate(games):
        now=day(m.day)
        key=m.day+'|'+m.league+'|'+str(m.week)
        if key not in params:
            idx=(datearr<now)&((league!=m.league)|(week<m.week))
            assert not idx[i] and (datearr[idx]<now).all()
            n=int(idx.sum())
            beta=np.zeros(16)
            if n>=80:
                weights=np.repeat(2.**((datearr[idx]-now)/80),2)
                a=X[idx].reshape(-1,16)
                a=a-np.average(a,axis=0,weights=weights)
                wx=a.T*weights
                beta=np.linalg.solve(wx@a+48*np.eye(16),wx@Y[idx].ravel())
            params[key]=dict(beta=beta,n=n,europa=int(idx[len(games):].sum()))
        result[i]=np.maximum(.1,base[i]+(X[i]@params[key]['beta']).clip(-.25,.25)*copas.SCALE[0])
    if export_final:
        cut=max(day(m.day) for m in games)+1
        idx=datearr<cut
        weights=np.repeat(2.**((datearr[idx]-cut)/80),2)
        design=X[idx].reshape(-1,16)
        design=design-np.average(design,axis=0,weights=weights)
        wx=design.T*weights
        b=np.linalg.solve(wx@design+48*np.eye(16),wx@Y[idx].ravel())
        save('h_cierre.json',dict(corte=str(date.fromordinal(cut)),beta=b,europa=int(idx[len(games):].sum()),
             domesticos=int(idx[:len(games)].sum()),penalizacion=48,semivida=80))
    return result,params

def h_predictions(games,hs,national,old,full,events):
    base=np.array([h['medias'] for h in hs])[:,:,0]
    orig=np.array([h['estimacion'] for h in hs])[:,:,0]
    replay,_=train_h(games,base,old,[])
    print('Desvío al reproducir H publicado',np.max(np.abs(orig-replay)),flush=True)
    assert np.allclose(orig,replay,rtol=0,atol=1e-8)
    sin,_=train_h(games,base,national,[])
    new,betas=train_h(games,base,full,events,True)
    save('ajuste_h.json',betas)
    return dict(sin=sin,panel=orig,uefa=new)

def v2_fit(engine,league,cut,wk,events):
    # Misma V2 de goles, con efectos de ataque/defensa compartidos y nivel local/visita por competición.
    domestic=[(*r,engine.remates.get((league,*r[:3])),0) for r in engine.partidos[league]
              if cut-VENTANA<=r[0]<cut and r[5]<wk]
    rows=domestic.copy()
    for j,code in enumerate(CUPS.values(),1):
        for g in events:
            t=day(g['d'])
            if g['cup']==code and t<cut:
                rows.append((t,*g['keys'],*g['stats'][:,0],g['wk'],g['stats'][:,1:3],j))
    assert all(r[0]<cut and (r[-1] or r[5]<wk) for r in rows)
    teams=sorted({t for r in rows for t in r[1:3]})
    ix={t:i for i,t in enumerate(teams)}
    n=len(teams);k=max(r[-1] for r in rows)+1
    a=np.array([ix[t] for r in rows for t in r[1:3]])
    b=a.reshape(-1,2)[:,::-1].ravel()
    competition=np.array([r[-1] for r in rows])
    # Un intercepto por lado equivale a intercepto global más localía en el caso nacional.
    group=(competition[:,None]*2+np.arange(2)).ravel()
    y=np.array([r[3:5] for r in rows],float)
    for j in range(k):
        keep=[i for i,r in enumerate(rows) if r[-1]==j and r[6] is not None and np.isfinite(r[6]).all()]
        if not keep:continue
        shots=np.stack([rows[i][6] for i in keep])
        conversion=y[keep].sum()/np.maximum(1,shots.sum((0,1)))
        q=shots@(conversion*[.25,.75])
        y[keep]=(1-PESO_REMATES)*y[keep]+PESO_REMATES*q
    y=y.ravel()
    weights=np.repeat(2.**(-np.array([cut-r[0] for r in rows])/MEDIA_VIDA),2)
    before={t for r in engine.partidos[league] if engine.inicio-380<=r[0]<engine.inicio for t in r[1:3]}
    own={t for r in domestic for t in r[1:3]}
    prior=np.array([PRIOR_NUEVO if t in own and t not in before else 0. for t in teams])
    start=np.r_[np.tile(np.log([1.51,1.23]),k),-prior,prior]
    pen=np.r_[0.,0.,np.full(2*k-2,3.),np.full(n*2,RIDGE)]
    size=len(start);coefs=start.copy()
    # Tres unos por observación. Acumular la Hessiana por índices evita materializar X densa.
    idx=np.stack([group,2*k+a,2*k+n+b])
    cross=np.array([i*size+j for i in idx for j in idx])
    for _ in range(25):
        mu=np.exp(coefs[idx].sum(0).clip(-4,3))
        grad=sum(np.bincount(i,weights*(mu-y),minlength=size) for i in idx)+pen*(coefs-start)
        hess=np.bincount(cross.ravel(),np.tile(weights*mu,9),minlength=size**2).reshape(size,size)
        hess.flat[::size+1]+=pen+1e-6
        step=np.linalg.solve(hess,grad)
        coefs-=step
        if abs(step).max()<1e-7:break
    else:raise ArithmeticError((league,cut,wk))
    return dict(inicio=coefs[:2*k],equipos={t:[coefs[2*k+i],coefs[2*k+n+i]] for t,i in ix.items()},
                n=len(rows),europa=len(rows)-len(domestic),ultima=max(r[0] for r in rows))

def v2_predict(fit,clubs):
    h,a=[fit['equipos'].get(t,[-PRIOR_NUEVO,PRIOR_NUEVO]) for t in clubs]
    return np.exp(fit['inicio'][:2]+[h[0]+a[1],a[0]+h[1]])

def train_v2(ms,games,vs,H,events):
    engine=Modelo(ms,2026)
    sets=defaultdict(list)
    for i,m in enumerate(games):sets[m.league,m.day,m.week].append(i)
    base=np.zeros((len(games),2));enh=base.copy()
    saved={};training=[]
    for (lg,d,wk),idx in sets.items():
        ref=v2_fit(engine,lg,day(d),wk,[])
        test=v2_fit(engine,lg,day(d),wk,events) if d>events[0]['d'] else ref
        assert test['ultima']<day(d)
        for i in idx:
            base[i]=v2_predict(ref,games[i].clubs)
            enh[i]=v2_predict(test,games[i].clubs)
        saved[lg]=dict(corte=d,jornada=wk,**test)
        training.append(dict(liga=lg,corte=d,jornada=wk,ultima=str(date.fromordinal(test['ultima'])),
                        n=test['n'],uefa=test['europa']))
    save('ultimo_v2.json',saved)
    finish=max(day(m.day) for m in games)+1
    save('v2_cierre.json',dict(corte=str(date.fromordinal(finish)),peso=PESO_V2,
         ligas={liga:v2_fit(engine,liga,finish,999,events) for liga in sorted(saved)}))
    save('cortes_v2.json',training)
    pred={k:(enh if k=='uefa' else base)**PESO_V2*np.maximum(.05,v)**(1-PESO_V2) for k,v in H.items()}
    actual_v=np.array([v['estimacion'] for v in vs])[:,:,0]
    print('Desvío al reproducir V2',np.max(abs(pred['panel']-actual_v)),flush=True)
    assert np.allclose(pred['panel'],actual_v,atol=1e-6,rtol=0)
    pred['panel']=actual_v
    return pred

def unpack(row):
    return np.array([x['local']*SIZE+x['visita'] for x in row['marcadores'][:3]],int),np.array(row['probabilidad'])

def run():
    ms,games,vs,hs,national,old,full,events=inputs()
    h=h_predictions(games,hs,national,old,full,events)
    v=train_v2(ms,games,vs,h,events)
    n=len(games)
    arr={}
    for tag,models,ref in [('H',h,hs),('V2',v,vs)]:
        for variant,mu in models.items():
            key=tag+'_'+variant
            p=distribution(mu,tag=='H')
            arr[key+'_goles']=mu
            arr[key+'_top']=np.argsort(-p,axis=1,kind='stable')[:,:3]
            arr[key+'_prob']=p@SIGN
            if variant=='panel':
                top,prob=map(np.array,zip(*(unpack(row) for row in ref)))
                if tag=='V2':
                    assert np.array_equal(top,arr[key+'_top']) and np.allclose(prob,arr[key+'_prob'])
                else:
                    arr['H_panel_mc_top']=top;arr['H_panel_mc_prob']=prob
            early=np.array([m.day<=events[0]['d'] for m in games])
            assert np.allclose(mu[early],models['panel'][early])
    arr.update(fecha=np.array([m.day for m in games]),jornada=np.array([m.week for m in games]),
               liga=np.array([m.league for m in games]),equipos=np.array([[m.panel['local'],m.panel['visita']] for m in games]),
               real=np.array([m.score for m in games],int),keys=np.array([x['key'] for x in hs]))
    np.savez_compressed(OUT/'modelos.npz',**arr)
    print('Distribuciones listas',flush=True)
    # Para el Híbrido se replica además el muestreo de la aplicación con las semillas originales.
    if '--solo-ajuste' in sys.argv:return
    sim={}
    for var in ['sin','uefa']:
        mu=h[var]
        def simulate(i):
            if np.array_equal(h['panel'][i],mu[i]) or np.max(abs(h['panel'][i]-mu[i]))<1e-12:
                return unpack(hs[i])
            return unpack(goal_sample(hs[i]['key'],mu[i,:,None]))
        with ThreadPoolExecutor(max_workers=3) as pool:
            items=list(pool.map(simulate,range(n)))
        sim['H_'+var+'_mc_top'],sim['H_'+var+'_mc_prob']=map(np.array,zip(*items))
        print('Híbrido',var,'completo',flush=True)
    np.savez_compressed(OUT/'simulacion.npz',**sim)
if __name__=='__main__':run()
