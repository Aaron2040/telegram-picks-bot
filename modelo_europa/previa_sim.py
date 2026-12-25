"""Simulación reproducible por bloques. La misma muestra alimenta el panel y la reproducción."""
import numpy as np
if __package__:
    from .entrenar import simulate
    from .indicadores import rank_events,breakdown
else:
    from entrenar import simulate
    from indicadores import rank_events,breakdown

BLOCK=100000
N=5*BLOCK

def reconcile(mu):
    p=np.array(mu,dtype=float,copy=True)
    if p.shape!=(2,10) or not np.isfinite(p).all() or (p<0).any():
        raise ValueError('Parámetros de partido no válidos')
    p[:,2]=np.maximum(p[:,2],p[:,0])
    p[:,1]=np.maximum(p[:,1],p[:,2])
    p[:,8]=np.minimum(p[:,8],p[:,1]-p[:,2])
    p[:,9]=p[::-1,2]-p[::-1,0]
    return p

def combined(g):
    p=np.array(g['estimacion'],float)
    p[:,0]=np.array(g['copas']['estimacion'])[:,0]
    return reconcile(p)

def block(model,index):
    if not 0<=index<N//BLOCK:raise ValueError('Bloque fuera de límites')
    seed=int(model['key'][1:])+index*(1<<44)
    return simulate(np.asarray(model['estimacion']),seed,BLOCK)

def play(model,number):
    if not 1<=number<=N:raise ValueError('Escenario fuera de rango')
    i,j=divmod(number-1,BLOCK)
    return block(model,i)[j].tolist()

def summarize(model):
    # Conservamos la frecuencia de los marcadores repetidos y solo un índice de reproducción.
    # No se consulta el marcador real para decidir qué escenarios son válidos.
    stats=np.empty((N,2,10),np.int32)
    for k in range(N//BLOCK):
        batch=block(model,k)
        if not (np.all(batch[:,:,0]<=batch[:,:,2]) and np.all(batch[:,:,2]+batch[:,:,8]<=batch[:,:,1])
                and np.all(batch[:,:,9]==batch[:,::-1,2]-batch[:,::-1,0]) and batch.min()>=0):
            raise ValueError('Escenario incoherente')
        stats[k*BLOCK:(k+1)*BLOCK]=batch
    return dict(**score_counts(stats[:,:,0]),cantidades=rank_events(stats),desglose=breakdown(stats))

def goal_sample(key,mu):
    scores=np.empty((N,2),np.int32)
    for i in range(N//BLOCK):
        scores[i*BLOCK:(i+1)*BLOCK]=simulate(np.asarray(mu),int(key[1:])+i*(1<<44),BLOCK,goals_only=True)[:,:,0]
    return score_counts(scores)

def score_counts(scores):
    h,v=scores[:,0],scores[:,1]
    width=int(v.max())+1
    codes=h*width+v
    counts=np.bincount(codes)
    top=np.argsort(-counts,kind='stable')[:5]
    picks=[dict(local=int(code//width),visita=int(code%width),veces=int(counts[code]),
                escenario=int(np.argmax(codes==code))+1) for code in top if counts[code]]
    return dict(marcadores=picks[:3],alternativas=picks[3:],size=N,
                probabilidad=[float(np.mean(h>v)),float(np.mean(h==v)),float(np.mean(h<v))],
                distintos=int(np.count_nonzero(counts)))

def worker(args):
    return summarize(dict(key=args[0],estimacion=args[1]))
