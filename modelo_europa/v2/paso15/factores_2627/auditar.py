"""Revisión independiente de los pronósticos que quedaron en el archivo de investigación."""
from datos_fc import *
import numpy as np
import csv
from collections import defaultdict
from datetime import datetime,timezone
def audit():
    verify()
    final=read(HERE/'resultados.json')
    x=read(P/'entradas.json')
    rows={j['id']:j for j in x}
    p=read(P/'pronosticos.json')
    models=read(P/'parametros.json')
    assert len(rows)==1320
    assert len(set((j['id'],j['factor']) for j in p))==len(p)
    assert all(sha256((HERE/n).read_bytes()).hexdigest()==v for n,v in read(P/'cierre.json').items())
    grouped=defaultdict(list)
    for j in p:
        row=rows[j['id']]
        k=j['factor']
        model=models[k]['bycut'][j['ajuste']]
        assert model['last']<model['cut']==row['cut']<=row['day']
        assert model['w']==row['w'] and model['lg']==row['lg'] and model['n']>=100
        m=np.array(row['prior'],float)
        z=(np.array(row['features'][k])-model['center'])/model['scale']
        w=np.array(model['weights'])
        assert np.all(w[[5,6]]==0)
        est=np.array(j['estimacion'],float)
        cols=list(range(10))+[11]
        np.testing.assert_allclose(m[:,cols]*np.exp(z[:,None]*w[cols]),est[:,cols],equal_nan=True)
        assert min(j['probabilidad'])>=0 and abs(sum(j['probabilidad'])-1)<1e-12
        assert abs(sum(est[:,10])-100)<1e-8
        goal=est[:,0]
        # Verificación independiente de la terna de marcadores, sin funciones de la aplicación.
        dist=[[mu**i/math.factorial(i) for i in range(24)] for mu in goal]
        grid=np.outer(*dist)
        top=sorted(((i,t) for i in range(24) for t in range(24)),key=lambda it:-grid[it])[:3]
        assert list(map(tuple,j['marcadores']))==top
        home,away=[int(t[0]) for t in row['actual']]
        label=1+(away>home)-(away<home)
        for v,scores in [(row['base']['p'],row['base']['top']),(j['probabilidad'],j['marcadores'])]:
            grouped[k].append([int(v.index(max(v))==label),int(scores[0]==[home,away]),int([home,away] in scores),-math.log(v[label])])
    for k,data in grouped.items():
        g=final['estudios'][k]
        means=np.array(data).reshape(-1,2,4).mean(0)
        assert len(data)==2*g['n']
        for ix,metric in enumerate(['1X2','top1','top3','logloss']):
            np.testing.assert_allclose(means[:,ix],[g['pares'][metric][j] for j in ['v2','fc']],atol=1e-11)
        for label in ['Amarillas','Expulsiones']:
            assert g['serie'][label]['delta']==0
    verify()
    print(len(rows),'partidos,',len(p),'pronósticos,',sum(len(j['bycut']) for j in models.values()),'ajustes cronológicos,',len(grouped),'señales. Comprobación correcta.')
if __name__=='__main__':audit()
