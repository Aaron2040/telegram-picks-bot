from selector import *
import math
def run_audit():
    verify()
    for f,h in read(P/'cierre.json').items():assert sha256((HERE/f).read_bytes()).hexdigest()==h
    saved=read(P/'comparacion.json')
    with np.load(P/'selector.npz',allow_pickle=False) as data:
        model=dict(data)
    rows,y,original,candidates,gains,support,_=fc.load()
    assert len(saved)==len(rows)==1320
    report=read(HERE/'resultados.json')['cronologico']
    for a,b in [('reward',gains),('ok',support)]:assert np.array_equal(model[a],b)
    trace={(item['cut'],item['lg'],item['week']):item for item in read(P/'cortes.json')}
    assert len(trace)==496
    for key,t in trace.items():
        day,league,week=key
        ds=[r['day'] for r in rows if r['day']<day and (r['lg']!=league or r['w']<week)]
        assert len(ds)==t['n'] and max(ds,default=None)==t['latest']
    for i,row in enumerate(rows):
        g=saved[i]
        assert g['id']==row['id'] and g['real']==row['actual'] and g['v2']==original[i]
        selected=g['cronologico']
        ix=fc.permitted(i,rows,range(len(rows)))
        # Limita físicamente todos los datos de entrenamiento a los disponibles en el momento.
        past={k:v[ix] for k,v in model.items()}
        check=route(past,np.arange(len(ix)),original[i],candidates[i],row['features'])
        assert check==selected
        assert all(f==BASE or s>=100 for f,s in zip(selected['fuentes'],selected['soporte']))
        assert len(set(tuple(t) for t in selected['marcadores']))==3
        for actual,ref in zip(selected['estimacion'],g['v2']['estimacion']):
            assert actual[5:7]==ref[5:7] and actual[11]==ref[11]
            assert actual[1]>=actual[2]+actual[8]>=0
    for mode in ['v2','cronologico']:
        vals=np.zeros(3);cnt=np.zeros(12);loss=0
        for d in saved:
            a,b=[t[0] for t in d['real']]
            p=d[mode]['probabilidad'];s=d[mode]['marcadores']
            sign=0 if a>b else 1 if a==b else 2
            vals+=[p.index(max(p))==sign,[a,b]==s[0],[a,b] in s]
            loss-=math.log(p[sign])
            for pred,real in zip(d[mode]['estimacion'],d['real']):
                for j,(q,yj) in enumerate(zip(pred,real)):
                    if None not in (q,yj):cnt[j]+=int(math.floor(q+.5)==math.floor(yj+.5))
        assert list(vals)==[report['metricas'][k]['antes' if mode=='v2' else 'despues'] for k in KEYS[:3]]
        assert abs(loss/len(rows)-report['metricas']['logloss']['v2' if mode=='v2' else 'fc'])<1e-12
        assert list(cnt)==[report['estadisticas'][k]['aciertos_v2' if mode=='v2' else 'aciertos_fc'] for k in fc.NAMES]
        print(mode,vals,cnt[CORE].sum(),loss/len(rows))
    try:predict_future('2026-12-22',rows[-1]['lg'],50,original[-1],{})
    except ValueError:pass
    else:raise ValueError('No bloqueó la fecha anterior')
    dummy=predict_future('2026-12-23',rows[-1]['lg'],50,original[-1],rows[-1]['features'])
    assert len(dummy['marcadores'])==3 and abs(sum(dummy['probabilidad'])-1)<1e-10
    verify()
    print('1320 decisiones iguales al retirar todos los datos no admisibles. Cortes',len(trace))
if __name__=='__main__':run_audit()
