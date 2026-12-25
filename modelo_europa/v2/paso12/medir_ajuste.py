"""Evaluación emparejada. La selección se basa solo en cortes anteriores."""
from pathlib import Path
import numpy as np
import csv,json
HERE=Path(__file__).resolve().parent
OUT=HERE/'resultados'
def dump(name,obj):
    (OUT/name).write_text(json.dumps(obj,default=lambda x:x.tolist(),ensure_ascii=False,allow_nan=False),encoding='utf8')
def export(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader();w.writerows(rows)
def read(name):return json.loads(Path(name).read_text(encoding='utf8'))
def load(tag):
    with np.load(OUT/(tag+'_pronosticos.npz'),allow_pickle=False) as f:return {k:f[k] for k in f.files}
def decision(p,q):
    return np.where(p[:,1]>=q*np.maximum(p[:,0],p[:,2]),1,p.argmax(1))
def grid(d):
    return {k[:-4]:{a:d[k[:-4]+'_'+a] for a in ('top','prob','mass','expected','xx')} for k in d if k.endswith('_top')}
def score(tbl,t,ix,q=1.):
    p=tbl['prob'][ix];pred=decision(p,q)
    pick=tbl['top'][ix]
    z=t[ix];truth=np.sign(z%24-z//24)+1
    assert np.allclose(p.sum(1),1) and np.all(p>0)
    G=np.array([z//24,z%24]).T
    return dict(n=len(ix),primero=int((z==pick[:,0]).sum()),top3=int((z[:,None]==pick).any(1).sum()),
        uno_uno=int((pick[:,0]==25).sum()),r11=int((z==25).sum()),masas11=tbl['xx'][ix].mean(),signo=int((pred==truth).sum()),
        x_reales=int((truth==1).sum()),x_elegidas=int((pred==1).sum()),x_aciertos=int(((pred==1)&(truth==1)).sum()),
        log_goles=-np.log(tbl['mass'][ix]).mean(),log_1x2=-np.log(p[np.arange(len(ix)),truth]).mean(),
        rps=(((p.cumsum(1)[:,:2]-(np.arange(2)>=truth[:,None]))**2).mean()),
        brier_x=((p[:,1]-(truth==1))**2).mean(),mae_goles=abs(tbl['expected'][ix]-G).mean())
def select(profiles,t,ix):
    m={k:score(v,t,ix) for k,v in profiles.items()}
    # Dos prioridades, manteniendo pérdida del marcador cercana al punto de partida.
    eligible=[k for k,v in m.items() if k!='base' and v['log_goles']<=m['base']['log_goles']+.01]
    if not eligible:eligible=[min((k for k in m if k!='base'),key=lambda k:m[k]['log_goles'])]
    main=max(eligible,key=lambda k:(m[k]['top3'],m[k]['primero'],-m[k]['log_goles']))
    loss=min((k for k in m if k!='base'),key=lambda k:m[k]['log_goles'])
    rules=(.65,.70,.75,.8,.85,.9,1.)
    options={q:score(profiles[main],t,ix,q) for q in rules}
    q=max(rules,key=lambda q:(options[q]['signo']+.25*options[q]['x_aciertos'],options[q]['signo'],q))
    return main,loss,q
def compare(tag):
    D=load(tag); profiles=grid(D)
    phase,t=D['phase'],D['t'];n=len(t)
    periods=sorted(np.unique(phase[:n]))
    final=periods[-1]
    tests={'previo':np.where(phase<final)[0],'final':np.where(phase==final)[0],'temporada':np.arange(n)}
    available=tests['previo']
    if tag=='EU':
        calendar=read(OUT/'calendario_uefa.json')
        cutoff=min(r['cut'] for i,r in enumerate(calendar) if phase[i]==final)
        available=available[D['dates'][available]<cutoff]
        tests['previo_disponible']=available
    candidate,proper,q=select(profiles,t,available)
    print(tag,'Fijado al último corte',candidate,proper,q)
    allmetrics=[dict(perfil=key,corte=block,**score(obj,t,ix)) for key,obj in profiles.items() for block,ix in tests.items()]
    export(tag+'_variantes.csv',allmetrics)
    def rolling():
        pred={k:arr.copy() for k,arr in profiles['base'].items()}
        config=[]
        for stage in [*periods,99]:
            prior=np.where(phase<stage)[0]
            # Para UEFA se excluye la parte no terminada antes del corte de la primera competición.
            if tag=='EU':
                calendar=read(OUT/'calendario_uefa.json')
                cutoff=min(r['cut'] for i,r in enumerate(calendar) if phase[i]==stage)
                prior=prior[D['dates'][prior]<cutoff]
            if len(prior)<(350 if tag!='EU' else 95):continue
            m,_,thr=select(profiles,t,prior)
            config.append(dict(periodo=stage,previos=len(prior),metodo=m,cociente=thr))
            for k in pred:
                if k=='mass' and stage==99:continue
                subset=phase[:len(pred[k])]==stage
                pred[k][subset]=profiles[m][k][subset]
        return pred,config
    move,cfg=rolling()
    active={'Base':(profiles['base'],1.),'Marcadores':(profiles[candidate],1.),'Selectiva':(profiles[candidate],.8),
            'Más empates':(profiles[candidate],.7),'Decisión':(profiles[candidate],q),'Pérdida':(profiles[proper],1.),'Progresiva':(move,1.)}
    all_segments=dict(tests)
    all_segments.update({str(k):np.flatnonzero(phase==k) for k in periods})
    all_segments.update({k:np.where(D['leagues'][:n]==k)[0] for k in sorted(set(D['leagues'][:n]))})
    summary={period:{k:score(obj,t,ix,ratio) for k,(obj,ratio) in active.items()} for period,ix in all_segments.items()}
    export(tag+'_comparacion.csv',[dict(bloque=b,perfil=k,**m) for b in summary for k,m in summary[b].items()])
    for name,r in summary['temporada'].items():
        print(name,r['primero'],r['top3'],r['uno_uno'],r['signo'],r['x_aciertos'],r['x_elegidas'],round(r['log_goles'],4),round(r['log_1x2'],4))
    print('Final',[(k,r['top3'],r['signo'],r['x_aciertos']) for k,r in summary['final'].items() if k in ('Base','Decisión','Más empates','Pérdida','Progresiva')])
    return dict(modelo=candidate,probabilidades=proper,regla=q,mensual=cfg,metricas=summary)
if __name__=='__main__':dump('evaluacion.json',{k:compare(k) for k in ['H','V2','EU']})
