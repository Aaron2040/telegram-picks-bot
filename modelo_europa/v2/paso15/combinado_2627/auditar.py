"""Control independiente de fechas, fuentes, composición y puntuación."""
from combinado import *
def audit():
    integrity()
    for name,h in read(PRIV/'cierre.json').items():
        assert sha256((HERE/name).read_bytes()).hexdigest()==h
    output=read(HERE/'resultados.json')
    data=read(PRIV/'comparacion.json')
    trace=read(PRIV/'cortes.json')
    rows=read(TRAIN/'privado/entradas.json')
    chosen={(g['liga'],g['jornada'],g['corte']):g for g in trace}
    forecasts={(x['id'],x['factor']):x for x in read(TRAIN/'privado/pronosticos.json')}
    assert len({d['id'] for d in data})==len(data)==1320
    assert len(chosen)==len(trace)==496
    for (lg,w,t),u in chosen.items():
        days=[r['day'] for r in rows if r['day']<t and (r['lg']!=lg or int(r['w'])<int(w))]
        assert len(days)==u['n'] and max(days,default=None)==u['ultimo']
    for mode in ['v2','cronologico','descriptivo']:
        counts=np.zeros(3,int); hits_team=Counter()
        ll=0.;eff=Counter()
        for g,row in zip(data,rows):
            assert g['id']==row['id'] and g['fecha']==row['day'] and g['real']==row['actual']
            pred=g[mode]
            h,a=[t[0] for t in g['real']]
            outcome=0 if h>a else (2 if h<a else 1)
            p=pred['probabilidad'];top=pred['marcadores']
            assert len(set(map(tuple,top)))==len(top)==3 and abs(sum(p)-1)<1e-10
            ll-=math.log(p[outcome])
            counts+=[p[outcome]==max(p),[h,a]==top[0],[h,a] in top]
            if mode!='v2':
                pick=chosen[g['liga'],g['jornada'],g['fecha']]['seleccion'] if mode=='cronologico' else FIXED
                prior=g['v2']
                routed=[forecasts.get((g['id'],k),prior) for k in pick]
                assert routed[0]['probabilidad']==p
                assert top[0]==routed[1]['marcadores'][0]
                original=routed[2]['marcadores']
                assert top[1:]==[score for score in original if score!=top[0]][:2]
                assert bool(pred['desplazado'])==(top[0] not in original)
                if pred['desplazado']:
                    eff['insertado']+=1
                    eff['gana']+=int([h,a]==top[0])
                    eff['pierde']+=int([h,a]==original[-1])
                for j,src in enumerate(routed[3:]):
                    for i in range(2):
                        assert pred['estimacion'][i][j]==src['estimacion'][i][j]
            for side,actual in zip(pred['estimacion'],g['real']):
                assert side[1]>=side[2]+side[8]>=0
                for k,(est,real) in enumerate(zip(side,actual)):
                    if est is not None and real is not None:
                        hits_team[NAMES[k]]+=int(math.floor(est+.5)==math.floor(real+.5))
        e=output['cronologico'] if mode=='v2' else output[mode]
        assert abs(e['metricas']['logloss']['v2' if mode=='v2' else 'fc']-ll/len(data))<1e-12
        for i,k in enumerate(KEYS[:3]):assert counts[i]==e['metricas'][k]['antes' if mode=='v2' else 'despues']
        for j in NAMES:assert hits_team[j]==e['estadisticas'][j]['aciertos_v2' if mode=='v2' else 'aciertos_fc']
        print(mode,counts.tolist(),sum(hits_team[NAMES[i]] for i in CORE),dict(eff))
    integrity()
if __name__=='__main__':audit()
