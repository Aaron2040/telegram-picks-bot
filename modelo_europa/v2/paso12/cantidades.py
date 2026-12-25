"""Ajuste robusto de las cantidades por equipo. No altera las distribuciones de marcador."""
from ajuste_conjunto import *
from modelo_europa.previa_sim import reconcile
from medir_ajuste import load
LABELS=['Goles','Remates','A puerta','Córners','Faltas','Amarillas','Rojas','Fueras de juego','Bloqueados','Paradas']
def train(p,a,mask):
    # Pérdida pseudo-Huber con penalización L2 hacia el predictor previo.
    sd=np.maximum(1,np.std(a[mask],axis=(0,1)))
    shifts=[];pred=p.copy()
    for j in [1,2,3,4,5,7,8]:
        x=p[:,:,j];y=a[:,:,j];prior=x[mask].mean()
        X=np.stack([np.ones_like(x),np.clip((x-prior)/sd[j],-3,3),np.tile([1.,-1.],(len(x),1))],2)
        d=X[mask].reshape(-1,3)
        z=((y[mask]-x[mask])/sd[j]).ravel()
        b=np.zeros(3)
        for _ in range(60):
            w=1/np.sqrt((d@b-z)**2+.15**2)
            cand=np.linalg.solve((d.T*w)@d+np.diag([200,600,600]),d.T@(w*z))
            if abs(cand-b).max()<1.e-7:
                b=cand;break
            b=cand
        shifts.append(dict(nombre=LABELS[j],parametros=b,media=prior,escala=sd[j]))
        pred[:,:,j]=np.maximum(.01,x+sd[j]*np.clip(X@b,-.35,.35))
    return pred,shifts
def single(tag,cohort):
    phase=load(tag)['phase']
    base=np.array([r[tag]['medias' if tag=='H' else 'estimacion'] for r in cohort],float)[:,:,:10]
    actual=np.array([r['real'] for r in cohort if r['y'] is not None],float)
    assert actual.shape==(270 if tag=='EU' else 1320,2,10) and np.isfinite(actual).all()
    n=len(actual);out=base.copy()
    coeff=[]
    for k in sorted(set(phase)):
        ids=np.flatnonzero(phase==k)
        cut=min(cohort[i]['cut'] for i in ids)
        mask=np.array([i for i in range(n) if cohort[i]['d']<cut and phase[i]<k],int)
        if len(mask)<50:continue
        pp,s=train(base,actual,mask)
        out[ids]=np.stack([reconcile(x) for x in pp[ids]])
        coeff.append(dict(periodo=k,antes=cut,ultimo=max(cohort[j]['d'] for j in mask),n=len(mask),parametros=s))
    assert np.all(np.isfinite(out)) and (out>=0).all() and np.array_equal(out[:,:,[0,6]],base[:,:,[0,6]])
    dump(tag+'_coef_conteos.json',coeff)
    evalrows=[]
    for name,z in [('Total',np.arange(n)),('Cierre',np.flatnonzero(phase==max(phase[:n])))]:
        for model,est in [('Base',base),('Prueba',out)]:
            hits=(np.floor(est[z]+.5)==actual[z]).sum((0,1))
            diff=abs(est[z]-actual[z]).mean((0,1))
            all_hits=(np.floor(est[z].sum(1)+.5)==actual[z].sum(1)).sum(0)
            for j,k in enumerate(LABELS):
                evalrows.append(dict(modelo=tag,corte=name,perfil=model,categoria=k,n=2*len(z),exactos=hits[j],tasa=hits[j]/(len(z)*2),mae=diff[j],exactos_total=all_hits[j]))
            print(tag,name,model,'aciertos',hits.sum(),'totales',all_hits.sum())
    future=[dict(id=g['id'],modelo=tag,fecha=g['d'],liga=g['lg'],equipo=g['names'][side],**dict(zip(LABELS,out[i,side]))) for i,g in enumerate(cohort) if i>=n for side in range(2)]
    return evalrows,future
if __name__=='__main__':
    ms,g,n,s,v,h=data()
    dom,eu=build(ms,g,v,h)
    rows=[];pr=[]
    for tag,arr in [('H',dom),('V2',dom),('EU',eu)]:
        r,q=single(tag,arr);rows+=r;pr+=q
    export('estadisticas.csv',rows);export('estimaciones_pendientes.csv',pr)
