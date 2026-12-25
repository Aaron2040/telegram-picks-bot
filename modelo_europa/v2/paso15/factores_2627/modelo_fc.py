"""FC.1 | Ajuste aislado de una variable y evaluación pareada por fecha."""
from datos_fc import HERE,P,S,FACTORS,NAMES,verify,save,read,sha256
from datetime import datetime,timezone
from collections import defaultdict
import numpy as np
import modelo as comp
assert comp.HERE==S
STATS=[0,1,2,3,4,7,8,9,11]
LABELS=['1X2','top1','top3','logloss','rps','ll_marcador']
MIN=100
L2=12.
R=10000
def numbers(x):
    if isinstance(x,np.ndarray):return numbers(x.tolist())
    if isinstance(x,list):return [numbers(t) for t in x]
    if isinstance(x,(np.integer,np.floating)):return numbers(x.item())
    if isinstance(x,float) and not np.isfinite(x):return None
    if isinstance(x,dict):return {k:numbers(v) for k,v in x.items()}
    return x
def fit(x,mu,y):
    """Solo recibe las filas de entrenamiento. Comparte la exposición fija entre modelos."""
    n=len(x)
    if n<MIN or x.std()<1e-9:return None
    center=float(x.mean());scale=float(x.std())
    u=(x-center)/scale
    weights=np.zeros(12)
    samples=np.zeros(12,int)
    for columns in [STATS[:-1],[11]]:
        m=mu[:,:,columns];t=y[:,:,columns]
        ix=np.isfinite(m+t).all(axis=(1,2))
        if ix.sum()<MIN:continue
        z=u[ix].reshape(-1,1)
        obs=t[ix].reshape(len(z),-1);base=m[ix].reshape(len(z),-1)
        beta=np.zeros(len(columns))
        for step in range(60):
            fitted=base*np.exp(z*beta)
            delta=(((fitted-obs)*z).sum(0)+L2*beta)/((fitted*z*z).sum(0)+L2)
            beta-=delta
            if np.max(abs(delta))<1e-9:break
        else:raise ArithmeticError('Fallo de convergencia')
        weights[columns]=beta
        samples[columns]=ix.sum()
    # Posesión local en puntos porcentuales. El ajuste visitante es su opuesto.
    diff=u[:,0]-u[:,1]
    resid=y[:,0,10]-mu[:,0,10]
    ok=np.isfinite(resid)
    if ok.sum()>=MIN and diff[ok].std()>1e-9:
        weights[10]=diff[ok]@resid[ok]/(diff[ok]@diff[ok]+L2)
        samples[10]=ok.sum()
    return dict(center=center,scale=scale,weights=weights,samples=samples)
def apply(x,mu,model):
    z=(x-model['center'])/model['scale']
    new=mu.copy()
    new[:,STATS]=mu[:,STATS]*np.exp(z[:,None]*model['weights'][STATS])
    delta=(z[0]-z[1])*model['weights'][10]
    new[:,10]=np.clip(mu[:,10]+np.array([delta,-delta]),0,100)
    assert np.array_equal(new[:,5:7],mu[:,5:7])
    assert abs(sum(new[:,10])-100)<1e-7
    assert np.all(new[:,0:11]>=0)
    return new
def permitted(i,rows,names):
    r=rows[i]
    return np.array([j for j in names if rows[j]['day']<r['cut'] and
                     (rows[j]['lg']!=r['lg'] or rows[j]['w']<r['w'])],int)
def rolling(rows,key,mu,y):
    keys=np.array([i for i,g in enumerate(rows) if key in g['features']],int)
    x=np.array([g['features'].get(key,[np.nan,np.nan]) for g in rows],float)
    groups=defaultdict(list)
    for i in keys:
        g=rows[i];groups[(g['cut'],g['lg'],g['w'])].append(i)
    trained=[];fitid=np.full(len(rows),-1,int);forecast=mu.copy()
    active=np.zeros((len(rows),12),bool)
    for (cut,lg,w),ids in sorted(groups.items()):
        ix=permitted(ids[0],rows,keys)
        model=fit(x[ix],mu[ix],y[ix])
        if model is None:continue
        latest=max(rows[j]['day'] for j in ix)
        assert latest<cut
        for j in ids:
            active[j]=model['samples']>=MIN
            forecast[j]=apply(x[j],mu[j],model)
            fitid[j]=len(trained)
        trained.append(dict(cut=cut,lg=lg,w=w,last=latest,n=len(ix),**model))
    # Modelo experimental posterior al cierre. Jamás se usa en los pares anteriores.
    final=fit(x[keys],mu[keys],y[keys])
    return forecast,active,fitid,dict(bycut=trained,after_close=final)
def scoreline(base,rates):
    score=comp.c.poisson(rates)
    aligned=score*(np.array(base['p'])/comp.signs(comp.c.poisson(base['mu'])))[comp.c.MASK]
    p=comp.signs(aligned/aligned.sum())
    assert np.allclose(p.sum(),1) and min(p)>0
    return score,p
def boot(dates):
    days,ix=np.unique(dates,return_inverse=True)
    n=len(days)
    block=np.zeros((n,len(dates)))
    block[ix.ravel(),np.arange(len(dates))]=1
    rnd=np.random.default_rng(2627)
    trials=rnd.multinomial(n,np.ones(n)/n,size=R)
    return trials,block
def intervals(weights,loss,ok=None):
    trials,block=weights
    if loss.ndim==1:loss=loss[:,None]
    if ok is None:ok=np.ones_like(loss,dtype=bool)
    sums=trials@(block@np.where(ok,loss,0))
    counts=trials@(block@ok.astype(float))
    ratio=np.divide(sums,counts,out=np.full_like(sums,np.nan),where=counts>0)
    return ratio
def compare(a,b,weight):
    diffs=intervals(weight,b-a)
    q=.025/18
    quantiles=np.quantile(diffs,[.025,.975,q,1-q],axis=0)
    out={}
    for t,label in enumerate(LABELS):
        metric=dict(v2=a[:,t].mean(),fc=b[:,t].mean(),delta=(b[:,t]-a[:,t]).mean(),
                    ic95=quantiles[:2,t],simultaneo=quantiles[2:,t])
        if t<=2:
            metric.update(antes=int(a[:,t].sum()),despues=int(b[:,t].sum()),
                       gana=int((b[:,t]>a[:,t]).sum()),pierde=int((b[:,t]<a[:,t]).sum()))
        out[label]=metric
    return out

def stats(before,after,y,on,weight):
    valid=np.isfinite(before+after+y).all(1)
    p,q=(np.abs(j-y).mean(1) for j in [before,after])
    hits=lambda z:(np.floor(z+.5)==np.floor(y+.5)).mean(1)
    a,b=hits(before),hits(after)
    subset=np.where(valid.any(0))[0]
    diff=intervals(weight,(q-p)[:,subset],valid[:,subset])
    bounds=np.nanquantile(diff,[.025,.975],axis=0)
    out={}
    for pos,k in enumerate(subset):
        ok=valid[:,k]
        out[NAMES[k]]=dict(pares=int(ok.sum()),con_ajuste=int(on[ok,k].sum()),mae_v2=p[ok,k].mean(),
              mae_fc=q[ok,k].mean(),delta=(q[ok,k]-p[ok,k]).mean(),ic95=bounds[:,pos],
              aciertos_v2=int(2*a[ok,k].sum()),aciertos_fc=int(2*b[ok,k].sum()))
    return out

def run():
    verify()
    for f,h in read(P/'cierre.json').items():
        assert sha256((HERE/f).read_bytes()).hexdigest()==h
    if (HERE/'resultados.json').exists():raise SystemExit('Evaluación ya cerrada')
    rows=read(P/'entradas.json')
    mu=np.array([r['prior'] for r in rows],float);y=np.array([r['actual'] for r in rows],float)
    labels=y[:,:,0].astype(int)
    days=np.array([r['day'] for r in rows]);all_ix=np.arange(len(rows))
    baseline=[]
    for j,row in enumerate(rows):
        s,t=comp.init(row['base'])
        baseline.append(comp.grade((s,np.asarray(row['base']['p'])),labels[j]))
    baseline=np.vstack(baseline)
    assert len(rows)==1320 and list(baseline[:,:3].sum(0))==[727,125,370]
    assert abs(baseline[:,3].mean()-.9683610224784338)<1e-10
    results={};models={};pred=[];masks={}
    wall=boot(days)
    for key in FACTORS:
        new,active,ids,models[key]=rolling(rows,key,mu,y)
        ix=all_ix[active[:,0]]
        assert len(ix)>0
        masks[key]=active[:,0]
        grades=baseline.copy()
        for i in ix:
            row=rows[i]
            s,p=scoreline(row['base'],new[i,:,0])
            grades[i]=comp.grade((s,p),labels[i])
            pred.append(dict(id=row['id'],factor=key,ajuste=int(ids[i]),probabilidad=p,
                     marcadores=comp.c.leading(s,3),estimacion=new[i]))
        w=boot(days[ix])
        subset=compare(baseline[ix],grades[ix],w)
        diff=compare(baseline,grades,wall)
        passes=bool(subset['logloss']['delta']<0 and subset['top3']['delta']>=0)
        parts=stats(mu[ix],new[ix],y[ix],active[ix],w)
        all_stats=stats(mu,new,y,active,wall)
        byleague={}
        for lg in sorted({r['lg'] for r in rows}):
            keep=[i for i in ix if rows[i]['lg']==lg]
            if keep:byleague[lg]=dict(n=len(keep),v2=baseline[keep].mean(0),ensayo=grades[keep].mean(0))
        results[key]=dict(n=len(ix),cortes=len(models[key]['bycut']),fechas=len(set(days[ix])),
            desde=min(days[ix]).item(),hasta=max(days[ix]).item(),disponibles=sum(key in row['features'] for row in rows),
            filtro=passes,pares=subset,temporada=diff,estadisticas=parts,serie=all_stats,ligas=byleague)
        print(key,len(ix),diff['1X2']['despues'],diff['top3']['despues'],round(diff['logloss']['delta'],6),passes,flush=True)
    verify()
    save(P/'parametros.json',numbers(models))
    save(P/'pronosticos.json',numbers(pred))
    save(HERE/'resultados.json',numbers(dict(fecha=datetime.now(timezone.utc).isoformat(),n=len(rows),
        referencia=baseline.mean(0),orden=LABELS,estudios=results)))
if __name__=='__main__':run()
