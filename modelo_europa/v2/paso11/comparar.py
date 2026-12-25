"""Informe del corte. Ningún resultado del periodo se usa para cambiar su propia predicción."""
from base_empates import *
import re,json
from europa import read,dump,csvout,OUT,TITLES
def compare():
    prior=read(OUT/'selectiva.json')
    # Fijar la regla por los 1069 primeros, y evaluar diciembre por separado.
    decision=max(prior['variantes'],key=lambda r:(r['anterior']['hits'],r['anterior']['x_hit']))
    order=max(prior['orden'],key=lambda r:(r['anterior'][0],-r['anterior'][1]))
    assert (decision['modelo'],decision['minimo'])==([8,240],.8) and (order['reg'],order['margen'])==(3000,0)
    ms,g,n,p,rows,h=data()
    stored=read(OUT/'liga_predicciones.json')
    x=np.array([features(m,v,r,{}, {})[:8] for m,v,r in zip(g,rows,h)])
    probs=np.array([v['probabilidad'] for v in rows])
    truth=np.array([m.score for m in g[:n]])
    y=np.sign(truth[:,1]-truth[:,0]).astype(int)+1
    mu=np.array([v['estimacion'] for v in rows])[:,:,0]
    mat=mass(mu)
    rank=np.argsort(-mat,axis=1,kind='stable')[:,:3]
    code=truth[:,0]*24+truth[:,1]
    months=np.array([m.day[:7] if m.score is not None else 'futuro' for m in g])
    adjusted=probs.copy();challenger=rank.copy();parameters=[]
    for period in sorted(set(months))[1:]:
        train=np.where(months[:n]<period)[0];ix=np.where(months==period)[0]
        params=fitdraw(x[train],(y[train]==1).astype(float),probs[train,1],240)
        adjusted[ix]=draw_apply(x[ix],probs[ix],params)
        multipliers=correct(mat,code,train,3000)
        scores=np.take_along_axis(mat[ix],rank[ix],axis=1)*multipliers[groups()[rank[ix]]]
        replace=(rank[ix,0]==25)&(scores[:,1:].max(1)>scores[:,0])
        challenger[ix[replace]]=np.take_along_axis(rank[ix],np.argsort(-scores,kind='stable'),axis=1)[replace]
        parameters.append(dict(corte=period,n=len(train),media=params[0],escala=params[1],coeficientes=params[2],ponderacion=multipliers))
    assert np.array_equal(np.sort(challenger,axis=1),np.sort(rank,axis=1))
    base=probs.argmax(1)
    prud=np.where(adjusted[:,1]>=.8*adjusted[:,[0,2]].max(1),1,base)
    wide=np.where(probs[:,1]>=.7*probs[:,[0,2]].max(1),1,base)
    opts=[base,prud,wide]
    ligas=np.array([m.league for m in g[:n]])
    def metrics(ix):
        result=[]
        for j,pick in enumerate(opts):
            actual=code[ix]
            r=grade(y[ix],(adjusted if j==1 else probs)[ix],pick[ix])
            given=rank[ix] if j==0 else challenger[ix]
            r.update(n=len(ix),top1=int((given[:,0]==actual).sum()),top3=int((given==actual[:,None]).any(1).sum()),unos=int((given[:,0]==25).sum()))
            result.append(r)
        return result
    subsets={'J2+':np.arange(n),'Agosto a noviembre':np.where(months<'2026-12')[0],'Diciembre':np.where(months=='2026-12')[0]}
    subsets.update({k:np.where(ligas==k)[0] for k in sorted(set(ligas))})
    comparison={k:metrics(ix) for k,ix in subsets.items()}
    assert [r['hits'] for r in comparison['J2+']]==[721,723,721] and all(r['top3']==370 for r in comparison['J2+'])
    print('Pruebas',[(k,[(x['hits'],x['x_pick'],x['x_hit'],x['top1'],x['top3'],x['unos']) for x in z]) for k,z in list(comparison.items())[:3]])
    rng=np.random.default_rng(20261224)
    conf={}
    for k in ['J2+','Diciembre']:
        ix=subsets[k]
        days,keys=np.unique([g[i].day for i in ix],return_inverse=True)
        sample=rng.multinomial(len(days),np.full(len(days),1./len(days)),size=5000)[:,keys].astype(float)
        sample/=sample.sum(1,keepdims=True)
        D=np.column_stack([(prud[ix]==y[ix])*1.-(base[ix]==y[ix]),(wide[ix]==y[ix])*1.-(base[ix]==y[ix]),
              (challenger[ix,0]==code[ix])*1.-(rank[ix,0]==code[ix])])
        conf[k]=np.quantile(sample@D,[.025,.975],axis=0).T
    print('Intervalos',conf['J2+'])
    dump('ajuste_final.json',dict(cortes=parameters,intervalos=conf,comparacion=comparison))
    csvout('comparacion.csv',[dict(muestra=tag,perfil=name,**{key:v for key,v in obj.items() if key not in ('matriz','recall')}) for tag,res in comparison.items() for obj,name in zip(res,['V2 base','Selectiva','Más empates'])])
    fixtures=[]
    for i,(m,v) in enumerate(zip(g,rows)):
        assert stored[i]['id']==m.panel['key']
        fixtures.append(dict(liga=m.league,fecha=m.day,jornada=m.week,local=m.panel['local'],visita=m.panel['visita'],
            final=m.score,p=probs[i],calibrada=adjusted[i],pick=[int(u[i]) for u in opts],
            primero=[int(rank[i,0]//24),int(rank[i,0]%24)],top3=[[int(k//24),int(k%24)] for k in challenger[i]],
            previsto=v['estimacion'],real=m.panel.get('real'),hasta=v['hasta']))
    dump('partidos_liga.json',fixtures)
    csvout('pronosticos_liga.csv',[dict(**{key:r[key] for key in ['liga','fecha','jornada','local','visita']},original='1X2'[r['pick'][0]],selectiva='1X2'[r['pick'][1]],mas_empates='1X2'[r['pick'][2]],pX_base=r['p'][1],pX_selectiva=r['calibrada'][1],principal_anterior='-'.join(map(str,r['primero'])),orden_nuevo=' / '.join('-'.join(map(str,s)) for s in r['top3']),resultado='-'.join(map(str,r['final'])) if r['final'] else '') for r in fixtures])
if __name__=='__main__':compare()
