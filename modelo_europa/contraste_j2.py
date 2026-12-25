"""Controles temporales de calibración sobre pronósticos guardados. No selecciona mirando al final."""
import json
import numpy as np
import temporada as t
import previa_fuentes as pf
import evaluar_temporada as evaluator
from marcador import distribution

def compare(data):
    games=sorted([g for g in data['historial']+data['games'] if g.get('real') and 'movil' in g],key=lambda g:g['fecha'])
    days=np.array([g['fecha'] for g in games])
    week=np.array([g['jornada'] for g in games])
    leagues=np.array([g['liga'] for g in games])
    y=np.array([g['real'] for g in games])
    mu=np.array([g['movil']['estimacion'] for g in games])[:,:,0]
    xi=np.array([g['movil']['ensayo']['estimacion'] for g in games])[:,:,0]
    grid,raw=distribution(mu)
    _,trial=distribution(xi)
    actual=(grid[None,:,:]==y[:,None,:,0]).all(axis=-1)
    total=np.concatenate((y,y.sum(axis=1,keepdims=True)),axis=1)
    means=np.asarray([g['movil']['medias'] for g in games])
    means=np.concatenate((means,means.sum(axis=1,keepdims=True)),axis=1)
    modal=np.zeros_like(total)
    check=np.zeros_like(total,dtype=bool)
    for i,g in enumerate(games):
        for e in g['movil']['desglose']:
            j,k=e['side'],e['stat']
            modal[i,j,k]=e['option']
            check[i,j,k]=evaluator.valid(g,e)
    # Compara tasas de empate, desenlaces de pocos goles y frecuencias observadas antes del partido.
    patterns=np.stack([grid[:,0]==grid[:,1],grid.sum(axis=1)<3,grid.min(axis=1)==0],axis=1)
    exact=np.floor(means+.5)
    options=np.stack([modal,exact,np.maximum(0,modal-1),modal+1],axis=1)
    matches=(options==total[:,None,:,:])&check[:,None,:,:]
    adapted=np.empty_like(modal)
    variants={}
    for i,g in enumerate(games):
        eligible=t.chronological_mask(days,week,leagues,np.ones(len(games),bool),g['fecha'],g['jornada'],g['liga'])
        picks=matches[eligible].sum(axis=0)
        adapted[i]=np.take_along_axis(options[i],picks.argmax(axis=0)[None,:,:],axis=0)[0]
        known=actual[eligible].sum(axis=0)
        expected=raw[eligible].sum(axis=0)
        ratio=(known+40)/(expected+40)
        grouped=((known@patterns+80)/(expected@patterns+80))
        team=eligible&(leagues==g['liga'])
        local=(actual[team].sum(axis=0)+20)/(raw[team].sum(axis=0)+20)
        for name,p in [('sin_ajuste',raw[i]),('once',trial[i]),('media_ambos',.5*(trial[i]+raw[i])),
                       ('sesgo_marcador',raw[i]*ratio),('sesgo_liga',raw[i]*local),
                       ('patrones',raw[i]*np.exp(patterns@np.log(grouped)))]:
            ids=np.argsort(-p,kind='stable')[:3]
            variants.setdefault(name,[]).append(int(actual[i,ids].any()))
    report={}
    for k,hits in variants.items():
        hh=np.array(hits)
        report[k]=dict(top3=int(hh.sum()),n=len(hh),tramo_final=int(hh[days>='2026-12-05'].sum()),n_final=int((days>='2026-12-05').sum()))
    report['cantidades']={k:int(((m==total)&check).sum()) for k,m in [('moda',modal),('media',exact),('adaptada',adapted)]}
    return report
if __name__=='__main__':
    data=json.loads(t.a.OUT.with_name('movil_'+t.a.SEASON+'.json').read_bytes())
    report=compare(data)
    pf.write(t.FOLDER/'calibracion.json',report)
    print(report)
