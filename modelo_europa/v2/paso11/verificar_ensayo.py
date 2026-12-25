"""Pruebas de separación temporal y paridad del comparador local."""
from europa import *
import numpy as np
def run():
    expected=read(OUT/'ajuste_final.json')
    games=read(OUT/'partidos_liga.json')
    prev=read(OUT/'liga_predicciones.json')
    played=[x for x in games if x['final'] is not None]
    assert len(played)==1320 and len(games)==1440
    assert len(set((r['liga'],r['fecha'],r['local'],r['visita']) for r in games))==1440
    for r,orig in zip(games,prev,strict=True):
        assert r['hasta']<r['fecha'] and r['jornada']>=2
        assert sorted(orig['top_original'])==sorted(r['top3'])
        assert len(set(map(tuple,r['top3'])))==3
        assert r['primero']==orig['top_original'][0]
        if r['primero']!=r['top3'][0]:assert r['primero']==[1,1]
        for k in ('p','calibrada'):assert abs(sum(r[k])-1)<1e-8 and min(r[k])>=0
        assert r['pick'][0]==np.argmax(r['p'])
        for j,k,w in [(1,'calibrada',.8),(2,'p',.7)]:
            a=r[k]
            assert r['pick'][j]==(1 if a[1]>=w*max(a[0],a[2]) else r['pick'][0])
    for t in expected['cortes']:
        assert sum(r['fecha'][:7]<t['corte'] for r in played)==t['n']
    for k,rows in expected['comparacion'].items():
        gg=[r for r in played if k=='J2+' or r['liga']==k or (k=='Diciembre' and r['fecha'][:7]=='2026-12') or (k=='Agosto a noviembre' and r['fecha']<'2026-12-01')]
        for i,m in enumerate(rows):
            assert m['n']==len(gg)
            result=[0 if a>b else 2 if a<b else 1 for a,b in (r['final'] for r in gg)]
            assert m['hits']==sum(r['pick'][i]==s for s,r in zip(result,gg))
            assert m['x_pick']==sum(r['pick'][i]==1 for r in gg)
            assert m['x_hit']==sum(r['pick'][i]==s==1 for s,r in zip(result,gg))
            assert m['top1']==sum((r['top3'][0] if i else r['primero'])==r['final'] for r in gg)
            assert m['top3']==sum(r['final'] in r['top3'] for r in gg)
    data=read(OUT/'torneos.json')
    fixtures=[r for v in data['copas'].values() for r in v['partidos']]
    assert len(set(g['id'] for g in fixtures))==396
    assert sum(g['goles'] is None for g in fixtures)==72
    for lg,t in data['copas'].items():
        assert len(t['tabla'])==36 and sum(x['gf'] for x in t['tabla'])==sum(x['gc'] for x in t['tabla'])
        for x in t['tabla']:
            assert x['pj']==x['g']+x['e']+x['p']==6
            assert x['pts']==3*x['g']+x['e'] and x['dg']==x['gf']-x['gc']
        for g in t['partidos']:
            z=g['previa']
            assert z['hasta']<z['corte']<=g['fecha']
            assert np.isclose(sum(z['probabilidad']),1)
            assert z['corte']<=min(m['fecha'] for m in t['partidos'] if m['jornada']==g['jornada'])
            if g['goles'] is None:assert 'stats' not in g
            else:assert np.isfinite(g['stats']).all() and np.array(g['stats']).shape==(2,10)
            if g['jornada']>=2:assert np.array(z['estimacion']).shape==(2,11)
        test=[g for g in t['partidos'] if g['jornada']>=2 and g['goles'] is not None]
        assert len(test)==90
        hits=sum(any(g['goles']==[m['local'],m['visita']] for m in g['previa']['marcadores'][:3]) for g in test)
        assert hits==data['metricas'][lg]['top3']
    print('OK. 1.320 ligas, 13 filtros, 3 perfiles, 108 clubes UEFA, 324 finalizados y 72 programados.')
if __name__=='__main__':run()
