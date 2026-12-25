"""Puntuación emparejada. El conjunto anterior se carga en modo lectura."""
from entrenar_v2 import *
from medir_siete import count_metrics
LABEL=['Híbrido J2','V2','V2 mensual']
MET=['log_marcador','log_1X2','RPS','top1','top3','signo','Brier','confianza']
def summaries(ms,gs,n,p,rows,hyb):
    g=gs[:n]
    vs=rows[:n]
    h=hyb[:n]
    updated=nv.read(OUT/'retrospectivo.json')
    v2=[updated[m.panel['key']] for m in g]
    actual=np.array([m.panel['real'] for m in g],float)
    score=actual[:,:,0]
    truth=np.sign(score[:,1]-score[:,0]).astype(int)+1
    ref=nv.read(P9/'comparacion.json')['Desde J2']
    names=list(ref['modelos']['V2']['por_equipo'])
    days=np.array([m.day for m in g]); leagues=np.array([m.league for m in g])
    week=np.array([m.week for m in g])
    flag=np.zeros((n,2,10),bool)
    for i,m in enumerate(g):
        for side,k,*_ in (m.panel.get('acta') or {}).get('differences',[]):flag[i,side,k]=True
    pred=np.array([[r['medias' if j==0 else 'estimacion'] for r in modeli] for j,modeli in enumerate([h,vs,v2])])
    assert np.isfinite(pred).all()
    counts=np.stack([count_metrics(actual,d) for d in pred])
    results=[];prob=[]; signed=[];modes=[]
    for j,mod in enumerate([h,vs,v2]):
        if j==0:pm=nv.ev.hybrid_density(list(zip(mod,[m.score for m in g])))
        else:pm=np.array([nv.poisson(x[:,0])[m.score] for x,m in zip(pred[j],g)])
        z=np.stack([nv.ev.grade(m,x['probabilidad'],x['marcadores'],t) for m,x,t in zip(g,mod,pm)])
        results.append(z)
        p1=np.array([x['probabilidad'] for x in mod]);prob.append(p1);signed.append(p1.argmax(1))
        modes.append(np.array([str(x['marcadores'][0]['local'])+'-'+str(x['marcadores'][0]['visita']) for x in mod]))
        if j<2:
            t=ref['modelos'][LABEL[j]]
            assert np.allclose(z.mean(0)[:6],[t['metricas'][s] for s in MET[:6]],atol=1e-9)
            for k,st in enumerate(names):
                assert np.allclose(counts[j].mean(0)[k::10],[t['por_equipo'][st][l] for l in ('acierto','mae','acierto_total','mae_total')])
    results=np.array(results);prob=np.array(prob);signed=np.array(signed)
    def stats(ix):
        slices=[]
        for j in range(3):
            arr=results[j,ix]
            c=counts[j,ix]
            conf=np.zeros((3,3),int)
            np.add.at(conf,(truth[ix],signed[j,ix]),1)
            assert conf.trace()==round(arr[:,5].sum())
            bins=[]
            for b in range(3,10):
                keep=np.minimum(9,(arr[:,-1]*10).astype(int))==b
                if keep.any():bins.append([b,int(keep.sum()),*arr[keep][:,[7,5]].mean(0)])
            slices.append(dict(k=arr[:,3:6].sum(0).astype(int),metrics=arr.mean(0),matrix=conf,bins=bins,
                ece=sum(r[1]*abs(r[2]-r[3]) for r in bins)/len(arr),stats=c.mean(0).reshape(4,10),
                exact=np.rint(c[:,:10].sum(0)*2).astype(int),total=np.rint(c[:,20:30].sum(0)).astype(int),
                near=(abs(np.floor(pred[j,ix]+.5)-actual[ix])<=1).mean((0,1)),
                bias=(pred[j,ix]-actual[ix]).mean((0,1)),modas=Counter(modes[j][ix]).most_common(4),
                confidence=prob[j,ix].mean(0)))
        return dict(n=int(ix.sum()),dias=len(set(days[ix])),desde=min(days[ix]),hasta=max(days[ix]),modelos=slices)
    all_games=days!=''
    masks={'Temporada J2+':all_games,'Antes de diciembre':days<'2026-12-01'}
    masks.update({month:np.char.startswith(days,month) for month in sorted(set(d[:7] for d in days))})
    masks.update({lg:leagues==lg for lg in sorted(set(leagues))})
    masks.update({'J'+str(k):week==k for k in np.unique(week)})
    by={key:stats(ix) for key,ix in masks.items()}
    pairs=[(0,1),(1,2),(0,2)]
    def compare(ix):
        dates,ids=np.unique(days[ix],return_inverse=True)
        ndate=len(dates)
        w=np.random.default_rng(20261222).multinomial(ndate,np.full(ndate,1/ndate),size=5000)
        wt=w[:,ids].astype(float);wt/=wt.sum(1,keepdims=True)
        bundle=[]
        for a,b in pairs:
            delta=np.column_stack([results[b,ix]-results[a,ix],counts[b,ix]-counts[a,ix]])
            ci=np.percentile(wt@delta,[2.5,97.5],axis=0)
            tally=[[int(((results[a,ix,t]==i)&(results[b,ix,t]==j)).sum()) for i,j in ((1,1),(1,0),(0,1),(0,0))] for t in range(3,6)]
            bundle.append(dict(delta=np.vstack((delta.mean(0),ci)).T,tally=tally))
        return bundle
    cis={name:compare(masks[name]) for name in ('Temporada J2+','2026-12')}
    extras={};aux=[]
    for k in ['posesion','bandas']:
        extra=[p['extras'][m.panel['key']][k] for m in g]
        pair=[x for x in extra if x['real'] is not None and x['previsto'] is not None]
        y=np.array([x['real'] for x in pair]);v=np.array([x['previsto'] for x in pair])
        assert np.isfinite(y).all() and np.isfinite(v).all()
        extras[k]=dict(n_real=sum(x['real'] is not None for x in extra),n_prev=sum(x['previsto'] is not None for x in extra),n=len(pair),
            total=y.size,mae=abs(y-v).mean(),hits=int((np.floor(y+.5)==np.floor(v+.5)).sum()),
            dec=int((np.floor(y*10+.5)==np.floor(v*10+.5)).sum()))
        aux.append([(x['real'] is not None,x['previsto'] is not None) for x in extra])
    teams=[side for v in vs for side in v['equipos']]
    losses=[a for t in teams for a in t['ausentes']]
    checks=[dict(liga=m.league,fecha=m.day,jornada=m.week,bloque='diciembre' if m.day>='2026-12-01' else 'previo',
            goles=int(score[i].sum()),remates=int(actual[i,:,1].sum()),corners=int(actual[i,:,3].sum()),
            posesion=int(aux[0][i][0]) or None,bandas=int(aux[1][i][0]) or None,
            parte_local=vs[i]['equipos'][0]['bajas'],parte_visitante=vs[i]['equipos'][1]['bajas'],
            alerta_tarjetas=int(flag[i].any())) for i,m in enumerate(g)]
    table('auditoria.csv',checks,',')
    ok=~flag[:,:,5]
    quality=dict(fuentes=Counter(m.source for m in ms if m.week==0),alerts=int(flag.sum()),flags_n=int(ok.sum()),
        mae_yellow=[abs(actual[:,:,5]-pp[:,:,5])[ok].mean() for pp in pred],
        partes=sum(t['bajas'] is not None for t in teams),once=sum(len(t['titulares'])==11 for t in teams),
        ausencias=len(losses),relevos=sum(bool(a['relevo']) for a in losses),
        completa=sum(all(t['bajas'] is not None for t in v['equipos']) for v in vs),
        liga_antes=Counter(m.league for m in ms if m.week==0),clubs=len(set((m.league,t) for m in g for t in m.clubs)),
        percentiles=np.percentile(actual,[0,25,50,75,100],axis=(0,1)),avg=actual.mean((0,1)),std=actual.std((0,1)),
        zeros=(actual==0).sum((0,1)))

    dump('resumen.json',dict(modelos=LABEL,metricas=MET,nombres=names,series=by,intervalos=cis,extras=extras,calidad=quality))
    table('metricas.csv',[dict(grupo=key,modelo=label,n=ss['n'],desde=ss['desde'],hasta=ss['hasta'],
        hits1=int(row['k'][0]),hits3=int(row['k'][1]),hits1X2=int(row['k'][2]),**dict(zip(MET,row['metrics'])),ECE=row['ece'])
        for key,ss in by.items() for label,row in zip(LABEL,ss['modelos'])])
    table('estadisticas.csv',[dict(grupo=key,modelo=label,estadistica=st,partidos=ss['n'],equipos=ss['n']*2,
        aciertos_equipo=row['exact'][i],tasa=row['stats'][0,i],mae_equipo=row['stats'][1,i],sesgo=row['bias'][i],
        a_uno_o_menos=row['near'][i],aciertos_total=row['total'][i],tasa_total=row['stats'][2,i],mae_total=row['stats'][3,i])
        for key,ss in by.items() for label,row in zip(LABEL,ss['modelos']) for i,st in enumerate(names)])
    table('diferencias.csv',[dict(grupo=key,comparado=LABEL[b],referencia=LABEL[a],metrica=name,diferencia=x[0],inf95=x[1],sup95=x[2])
        for key in cis for (a,b),pair in zip(pairs,cis[key]) for name,x in zip(MET+[s+' '+st for s in ['acierto','MAE','acierto total','MAE total'] for st in names],pair['delta'])])
    for key in cis:
        print(key,by[key]['n'])
        for row in by[key]['modelos']:
            print(row['k'],np.round(row['metrics'][:3],5),row['exact'].sum(),row['total'].sum())
    print('Datos compartidos',extras,'banderas',quality['alerts'])
if __name__=='__main__':summaries(*data())
