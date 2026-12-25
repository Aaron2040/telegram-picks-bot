"""V2 combinada. Congela los marcadores del paso 9 y usa el cabezal 1X2 del paso 13."""
import json,sys,csv,os
from pathlib import Path
from collections import Counter
import numpy as np
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'paso13'
SOURCE=HERE.parent/'paso9/resultados/panel.json'
OUT=HERE/'resultados'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(PREV))

def load(p):
    return json.loads(p.read_text(encoding='utf8'))

def write(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'),
                              default=lambda a:a.tolist()),encoding='utf8')
    tmp.replace(path)

def identity(row):
    return tuple(row[k] for k in ('liga','fecha','jornada','local','visita'))

def closing_h(engine,games,hs,events,history,cut):
    # Conservar los plazos por jornada aunque un partido futuro se haya adelantado.
    raw=[]
    for m,h in zip(games,hs):
        raw.append((m.day,m.league,m.week, (m.panel['local'],m.panel['visita']),m.score,
                    np.asarray(h['medias'])[:,0]))
    for e in events:
        prior=[g['stats'][:,0] for g in events if g['cup']==e['cup'] and g['d']<e['d']]
        mean=(np.sum(prior,axis=0)+8*np.array([1.51,1.23]))/(len(prior)+8)
        raw.append((e['d'],e['cup'],e['wk'],e['names'],e['stats'][:,0],mean))
    X=[];Y=[];W=[]
    for d,lg,w,(a,b),goals,base in raw:
        assert d<cut
        x,_=engine.copas.build_row(dict(local=a,visita=b,fecha=d),history)
        X.append(x[:,0,:])
        Y.append(np.clip((np.asarray(goals)-base)/engine.copas.SCALE[0],-2,2))
        W.append(2**((engine.day(d)-engine.day(cut))/80))
    def fit(liga=None,week=999):
        mask=np.array([lg!=liga or w<week for d,lg,w,*_ in raw])
        a=np.array(X)[mask].reshape(-1,16)
        weights=np.repeat(np.array(W)[mask],2)
        a=a-np.average(a,axis=0,weights=weights)
        cross=a.T*weights
        return np.linalg.solve(cross@a+48*np.eye(16),cross@np.asarray(Y)[mask].ravel())
    return fit

def combined():
    import uefa as engine
    ms,games,_,hs,_,_,full,events=engine.inputs()
    archive=PREV/'resultados'
    panel=load(SOURCE)
    club=load(archive/'v2_cierre.json')
    for league in club['ligas'].values():
        league['inicio']=np.asarray(league['inicio'],dtype=float)
    adjustment=load(archive/'h_cierre.json')
    cut=club['corte']
    assert cut==adjustment['corte'] and max(e['d'] for e in events)<cut
    assert len(events)==adjustment['europa']==324
    hfit=closing_h(engine,games,hs,events,full,cut)
    assert np.allclose(hfit(),adjustment['beta'])
    reg=engine.Modelo(ms,2026)
    adjusted={}
    source={identity(m.panel):m for m in ms if m.panel and m.week>=2}
    assert len(source)==len(panel['juegos'])
    latest={k:max(m.week for m in games if m.league==k) for k in club['ligas']}
    with np.load(archive/'modelos.npz',allow_pickle=False) as arr:
        ids=[(lg,d,int(w),*teams) for lg,d,w,teams in zip(arr['liga'],arr['fecha'],arr['jornada'],arr['equipos'])]
        seen=dict(zip(ids,range(len(ids))))
        assert len(seen)==len(games)==len(ids)
        past=arr['V2_uefa_prob']
        baseline=arr['V2_panel_prob']
        actual=arr['real']
    log=[];samples={k:[] for k in panel['comparacion']}
    for key,row in panel['juegos'].items():
        fixture=identity(row)
        m=source.pop(fixture)
        assert m.panel['key']==key and row['hasta']<row['corte']<=m.day
        if m.score is None:
            # Las previstas solo consumen el corte anterior y las medias prepartido.
            assert fixture not in seen and row['corte']==cut
            rates=club['ligas'][m.league]
            beta=adjustment['beta']
            if latest[m.league]>=m.week:
                lookup=(m.league,m.week)
                if lookup not in adjusted:
                    adjusted[lookup]=(engine.v2_fit(reg,m.league,engine.day(cut),m.week,events),hfit(*lookup))
                rates,beta=adjusted[lookup]
            assert m.panel['movil']['hasta']<cut
            features,_=engine.copas.build_row(dict(m.panel,fecha=cut),full)
            mu=np.asarray(m.panel['movil']['medias'])[:,0]
            delta=features[:,0,:]@np.array(beta)
            hybrid=np.maximum(.1,mu+np.clip(delta,-.25,.25)*engine.copas.SCALE[0])
            raw=engine.v2_predict(rates,m.clubs)
            blend=raw**engine.PESO_V2*hybrid**(1-engine.PESO_V2)
            p=(engine.distribution(blend[None,:],False)@engine.SIGN)[0]
        else:
            i=seen.pop(fixture)
            assert np.array_equal(m.score,actual[i]) and np.allclose(row['probabilidad'],baseline[i])
            p=past[i]
            a,b=m.score
            sign=int(np.sign(b-a))+1
            hits=[(s['local'],s['visita'])==(a,b) for s in row['marcadores'][:3]]
            record=[int(hits[0]),int(any(hits)),int(p.argmax()==sign),int(baseline[i].argmax()==sign)]
            samples['Desde J2'].append(record)
            if m.day>='2026-12-01':samples['Diciembre'].append(record)
            if (m.panel.get('hibrido') or {}).get('probabilidad'):samples['Híbrido habitual'].append(record)
        assert len(p)==3 and np.isfinite(p).all() and (p>=0).all() and abs(p.sum()-1)<1e-9
        # No mezclar los goles ni reordenar los marcadores usando el resultado.
        row['probabilidad']=p.tolist()
        log.append(dict(liga=m.league,fecha=m.day,jornada=m.week,local=fixture[3],visita=fixture[4],
            corte_exclusivo=row['corte'],marcadores=' / '.join(f"{s['local']}-{s['visita']}" for s in row['marcadores'][:3]),
            p1=p[0],px=p[1],p2=p[2],signo='1X2'[p.argmax()],resultado='' if m.score is None else f'{m.score[0]}-{m.score[1]}'))
    assert not source and not seen
    for k,stats in panel['comparacion'].items():
        total=np.array(samples[k]).sum(0).tolist()
        old=stats['modelos']['V2']
        print(k,len(samples[k]),old,total)
        assert len(samples[k])==stats['n'] and old==[total[0],total[1],total[3]]
        stats['modelos']['V2']=total[:3]
    assert panel['comparacion']['Desde J2']['modelos']['V2']==[125,370,727]
    panel['comparacion']={'Desde J2':panel['comparacion']['Desde J2'],**panel['comparacion']}
    panel['metodo'].update(version='v2_combinada',origenMarcador='V2',origenSigno='V2 + UEFA',
                           partidosUEFA=len(events),corteExclusivo=cut)
    with (OUT/'pronosticos.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(log[0]),delimiter=';')
        w.writeheader();w.writerows(log)
    write(OUT/'panel.json',panel)
    print('Guardados',len(log),sum(not x['resultado'] for x in log),'pendientes')

if __name__=='__main__':
    combined()
