"""Clasificador binomial en dos etapas. La política de decisión no cambia los porcentajes."""
from ajuste_conjunto import *
from medir_ajuste import load,grid,score,select,decision
from base_empates import fitdraw
def sigmoid_fit(x,y,p,reg,train,idx):
    pars=fitdraw(x[train],y[train].astype(float),p[train],reg)
    mn,sd,b=pars
    z=np.log(p[idx]/(1-p[idx]))+np.clip(b[0]+np.clip((x[idx]-mn)/sd,-3,3)@b[1:],-1.2,1.2)
    return 1/(1+np.exp(-z)),pars
def classify(rows,tag):
    d=load(tag);t=d['t'];n=len(t)
    assert np.all(d['dates']==[r['d'] for r in rows])
    dist=grid(d);base=dist['base'];p=base['prob'];x=np.array([r['x'] for r in rows])
    phase=d['phase'];periods=sorted(set(phase[:n]))
    correct=np.sign(t%24-t//24)+1
    a=p[:,0]/(p[:,0]+p[:,2])
    x_sign=np.column_stack([p[:,0]-p[:,2],p[:,1],x[:,0],x[:,11:]])
    x_draw=np.column_stack([p[:,1],abs(p[:,0]-p[:,2]),base['expected'].sum(1),abs(x[:,0]),x[:,1:11],abs(x[:,11:])])
    signal={}
    coeff={}
    for num,reg in [(0,80),(1,80),(1,320),(2,80),(2,320),(2,1280)]:
        name=f'{num}-{reg}'
        key=np.r_[p].copy()
        params=[]
        for cut in [*periods,99]:
            ix=np.flatnonzero(phase==cut)
            day0=min(rows[i]['cut'] for i in ix)
            tr=np.array([i for i in range(n) if phase[i]<cut and rows[i]['d']<day0],int)
            if len(tr)<40:continue
            mask=tr[correct[tr]!=1]
            local,cs=sigmoid_fit(x_sign[:,:(2,3,14)[num]],correct==0,a,reg,mask,ix)
            draw,cd=sigmoid_fit(x_draw[:,:(3,4,24)[num]],correct==1,p[:,1],reg,tr,ix)
            key[ix]=np.stack([(1-draw)*local,draw,(1-draw)*(1-local)],axis=1)
            params.append(dict(periodo=cut,n=len(tr),corte=day0,ultimo=max(rows[i]['d'] for i in tr),empate=list(cd),local=list(cs)))
        assert np.allclose(key.sum(1),1)
        coeff[name]=params
        signal[name]=key
        # Una alternativa cambia la dirección de la victoria sin recalibrar la masa de empate.
        sign=key[:,0]/(1-key[:,1])
        signal[name+'-xbase']=np.stack([(1-p[:,1])*sign,p[:,1],(1-p[:,1])*(1-sign)],axis=1)
    signal['base']=p
    cutoff=min(rows[i]['cut'] for i in range(n) if phase[i]==periods[-1])
    train=np.array([i for i in range(n) if phase[i]<periods[-1] and rows[i]['d']<cutoff])
    test=np.where(phase==periods[-1])[0]
    masks={'seleccion':train,'final':test,'temporada':np.arange(n)}
    def evaluate(pred,z,ratio):
        return score(dict(base,prob=pred),t,z,ratio)
    def best(z):
        # Objetivo principal para esta rama, detectar empates con un coste acotado en 1X2.
        # Se descartan probabilidades con un deterioro de log loss mayor que .005.
        entries=[]
        ref=evaluate(p,z,1)
        for k,pr in signal.items():
            for ratio in [.65,.70,.75,.80,.90,1.]:
                r=evaluate(pr,z,ratio)
                if r['log_1x2']>ref['log_1x2']+.005:continue
                if r['signo']<ref['signo']-int(.003*len(z)):continue
                entries.append((r['signo']+.25*r['x_aciertos'],-r['log_1x2'],ratio,k))
        key=max(entries)
        return key[-1],key[-2]
    select_pre=best(train);select_next=best(np.arange(n))
    def pick(x):
        return min(signal,key=lambda k:evaluate(signal[k],x,1.)['log_1x2'])
    pinned,_,_=select(dist,t,train)
    future,_,_=select(dist,t,np.arange(n))
    configs={'Base':('base','base',1.),'Antes del cierre':(pinned,*select_pre),'Candidato':(future,*select_next),
             'Selectiva':(future,pick(train),.8),'Más empates':(future,pick(train),.70)}
    metrics={}
    print(tag)
    for label,(goals,sign,ratio) in configs.items():
        tbl=dict(dist[goals],prob=signal[sign])
        metrics[label]={kk:score(tbl,t,z,ratio) for kk,z in masks.items()}
        print(label,goals,sign,ratio,[(r['signo'],r['x_aciertos'],r['x_elegidas'],r['top3'],round(r['log_1x2'],4))for r in list(metrics[label].values())[1:]])
    dump(tag+'_coef_signo.json',coeff)
    np.savez_compressed(OUT/(tag+'_signos.npz'),**signal)
    dump(tag+'_eleccion.json',dict(reglas=configs,metricas=metrics))
    export(tag+'_signos.csv',[dict(corte=k,variables=name,ratio=ratio,**{a:v for a,v in evaluate(q,z,ratio).items() if a in ('n','signo','x_aciertos','x_elegidas','x_reales','log_1x2','brier_x','rps')}) for name,q in signal.items() for k,z in masks.items() for ratio in [.65,.70,.75,.80,.90,1.]])
if __name__=='__main__':
    ms,g,n,s,v,h=data()
    dom,eu=build(ms,g,v,h)
    for tag,records in [('H',dom),('V2',dom),('EU',eu)]:
        classify(records,tag)
