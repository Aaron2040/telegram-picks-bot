"""Comparación progresiva de regularización y contracción de efectos, con diciembre reservado."""
from entrenar_siete import *
from itertools import product
import medir_siete as evaluation

def evaluate_grid(ms,d):
    days,done,target,y=units(ms)
    config=windows()
    # Atenuar las señales nuevas y calibrar la diferencia local-visitante conservando el total.
    grid=list(product((15,150,1000,4000),(.05,.15,.30,.55,.80,1.),(.85,1.,1.15),(1.,.95,1.05)))
    sums=np.zeros(len(grid));top3=np.zeros(len(grid));n=0
    sections=[]; chosen={};final={}
    for j,cut in enumerate(FOLDS):
        previous=done&(days<cut)
        ix=(target&(days>=cut)) if cut==FINAL else (done&(days>=cut)&(days<FOLDS[j+1]))
        assert max(days[previous])<cut
        c=config[cut]['puerta']
        forecasts={};models={}
        for code in ('P','V2'):
            mat=design_for(d,c,code)
            for penalty in ((15,) if code=='P' else sorted({a for a,b,r,s in grid})):
                model=fit(mat,d[1],y,previous,(BASE[0],penalty,mat.shape[-1]))
                model['variables']=list(NAMES[:5])+['puerta_favor','puerta_permitida_rival']+EXTRA[code]
                models[code,penalty]=model
                forecasts[code,penalty]=predict(model,mat,d[1],ix)
        # Seleccionar antes de leer las etiquetas del corte.
        best=int(np.argmin(sums)) if n else grid.index((15,1.,1.,1.))
        sections.append(dict(corte=cut,n=n,parametros=grid[best],ultimo_dato=str(max(days[previous]))))
        if cut==FINAL:
            final=dict(presion=models['P',15],ampliado=models['V2',grid[best][0]],parametros=grid[best],hasta_exclusivo=cut)
        else:
            observed=y[ix]
            fact=np.array([sum(math.lgamma(b+1) for b in a) for a in observed])
        for t,(penalty,weight,slope,scale) in enumerate(grid):
            if cut==FINAL and t!=best:continue
            v=forecasts['V2',penalty]*weight+(1-weight)*forecasts['P',15]
            v=(v.mean(axis=1,keepdims=True)*(1-slope)+slope*v).clip(.05)*scale
            if t==best:
                for i,pair in zip(np.flatnonzero(ix),v):
                    if target[i]:chosen[int(i)]=(pair,weight)
            if cut==FINAL:continue
            loss=(v-observed*np.log(v)).sum(axis=1)+fact
            sums[t]+=loss.sum()
            bins=np.arange(10)
            pm=np.exp(-v[:,:,None]+np.log(v)[:,:,None]*bins-np.array([math.lgamma(k+1) for k in bins]))
            joint=(pm[:,0,:,None]*pm[:,1,None,:]).reshape(len(v),-1)
            ids=np.argpartition(-joint,2,axis=1)[:,:3]
            top3[t]+=((ids==(observed[:,0]*10+observed[:,1])[:,None]).any(axis=1)&(observed.max(1)<10)).sum()
        if cut!=FINAL:n+=int(ix.sum())
    assert len(chosen)==1440 and n==4297
    table('ajustes.csv',[dict(regularizacion=a,peso_individual=b,diferencia=r,escala=s,n=n,log_loss=sums[t]/n,top3=top3[t]/n)
                            for t,(a,b,r,s) in enumerate(grid)])
    write('seleccion.json',dict(cortes=sections,n=n,configuraciones=len(grid),regla='log loss previo',top3_validacion_max=float(max(top3)/n)))
    print('Ajustes',len(grid),'max. top3 validación',max(top3)/n,'selección',sections[-1],flush=True)
    return chosen,final

def run_grid():
    ms=matches()
    d=prepare_seven(ms)
    chosen,model=evaluate_grid(ms,d)
    old=read(OUT/'previsiones_auditoria.json')
    for i,row in zip(sorted(chosen),old,strict=True):
        assert row['fecha']==ms[i].day and row['local']==ms[i].panel['local']
        raw=row.get('SIN',row['V2'])
        row['SIN']=raw
        goals,w=chosen[i]
        combined=w*np.array(raw['estimacion'])+(1-w)*np.array(row['P']['estimacion'])
        combined[:,0]=goals
        row['V2']={'estimacion':combined.tolist()}
    write('previsiones_auditoria.json',old)
    write('modelo_regularizado.json',model)
    LABELS['SIN']='Con nombres y posesión sin regularizar'
    evaluation.evaluate_six(ms)
    from extras_panel import enrich
    enrich()
if __name__=='__main__':run_grid()
