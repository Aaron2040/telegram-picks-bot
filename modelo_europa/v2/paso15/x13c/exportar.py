"""Recuperar exactamente los tres modelos LC, sin usar etiquetas de prueba."""
from pathlib import Path
import os
from ..x13.ampliacion.entrenar import (A,ax,mo,sp,np,read,digest,ensure,train_weighted,
                                       cup_features,normalize,F,YEAR)
from ..x13.ampliacion.fuentes import HERE
from ..corte_sellados import x5

def export(folder):
    folder=Path(folder)
    info=read(HERE/'cierre.json')
    for name,sha in info['archivos'].items():
        ensure(digest(HERE/name)==sha,'Cambio en la receta original')
    ensure(digest(A/'predicciones.npz')==info['predicciones'],'Predicciones LC diferentes')
    games=read(A/'union.json')
    rows=[g for g in games if g['kind']=='L']
    X,ys,y=mo.features(rows)
    extra,U,uy=cup_features([g for g in games if g['y']<YEAR])
    ensure(max(g['day'] for g in games if g['y']<YEAR)<min(g['day'] for g in rows if g['y']==YEAR),'Corte')
    store={}
    with np.load(A/'predicciones.npz',allow_pickle=False) as preds:
        for field in ('faltas','fueras','paradas'):
            j=F.index(field)
            use=(ys<YEAR)&np.isfinite(y[:,:,j]).all(1)
            valid=np.isfinite(uy[:,:,j]).all(1)
            x=np.concatenate((X[use,:,j],U[valid,:,j]))
            truth=np.concatenate((y[use,:,j],uy[valid,:,j]))
            w=np.r_[np.ones(use.sum()),[mo.WEIGHT[g['kind']] for g,ok in zip(extra,valid) if ok]]
            model=train_weighted(x,truth,j,w)
            body=model.model_to_string()
            frozen=sp.lgb.Booster(model_str=body)
            mu=sp.predict(frozen,X[ys==YEAR,:,j])
            np.testing.assert_allclose(mu,preds[field+'_LC'],atol=1.e-12,rtol=0)
            store[field]=body
            print(field,len(x),len(mu),'previsiones reproducidas')
    payload=dict(modelos=store,version='X13-C1',origen=info['predicciones'],lightgbm=sp.lgb.__version__)
    path=folder/'modelos.json'
    if path.exists():ensure(digest(path)==x5.proof(payload),'Otro paquete instalado')
    else:x5.write_once(path,payload)
    print('sha256',digest(path))

if __name__=='__main__':export(ax.PR/'x13c')
