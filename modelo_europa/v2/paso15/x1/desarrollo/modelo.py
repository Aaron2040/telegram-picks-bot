"""X1. Ajuste GLM L2 con estadísticos suficientes por equipo y sin dependencias de producción."""
import hashlib
import math
import numpy as np

from .cobertura import HISTORY

GRID = (3,12,48)
LAYOUT = {
    'descanso':['dias'],
    'sede':['gf','gc'],
    'acciones':[k+'_'+s for k in HISTORY for s in ('favor','contra')],
    'carga':['uefa14']
}


def club_id(lg,team):
    return hashlib.sha256(f'{lg}/{team}'.encode('utf8')).hexdigest()[:20]


def design(games, blocks, fit=None):
    # Cada fila representa a un equipo. El orden local/visitante es fijo.
    if fit is None:
        leagues = sorted({g['lg'] for g in games})
        clubs = sorted({club_id(g['lg'],t) for g in games for t in g['teams']})
        labels = ['local']+[f'{role}.{s}' for b in blocks for role in ('equipo','rival')
                            for s in LAYOUT[b]]
        fit = dict(ligas=leagues,clubes=clubs,variables=labels,bloques=blocks)
    elif fit['bloques']!=blocks:
        raise ValueError('Esquema incompatible')
    leagues,clubs = fit['ligas'], fit['clubes']
    index = {k:j for j,k in enumerate(clubs)}
    size = len(clubs)
    cats, values = [],[]
    for g in games:
        pair = [index.get(club_id(g['lg'],t)) for t in g['teams']]
        for j in (0,1):
            # El primer coeficiente es una referencia estructural fija para equipos nuevos.
            attack = len(leagues)+1+pair[j] if pair[j] is not None else 0
            defense = len(leagues)+1+size+pair[1-j] if pair[1-j] is not None else 0
            cats.append([leagues.index(g['lg'])+1,attack,defense])
            values.append([1-j]+[v for b in blocks for s in (j,1-j) for v in g['features'][b][s]])
    data = np.asarray(values,dtype=float)
    if not np.isfinite(data).all():
        raise ValueError('Entrada ausente')
    if 'media' not in fit:
        fit['media'] = data.mean(0).tolist()
        sd = data.std(0)
        if np.any(sd < 1e-10):
            raise ValueError('Variable constante')
        fit['escala'] = sd.tolist()
    z = (data-fit['media'])/fit['escala']
    dense = np.column_stack([np.ones(len(z)),z])
    return fit, (np.asarray(cats),dense,1+len(leagues)+size*2)


def linear(X,b):
    cats,z,m = X
    return b[cats].sum(1)+z@b[m:]


def solve(X, response, penalty, prop):
    """Newton para dos GLM canónicos. La matriz de categorías usa solo tres índices por fila."""
    cats,z,m = X
    y = np.asarray(response,dtype=float)
    size = m+z.shape[1]
    reg = np.full(size,float(penalty))
    reg[m] = 0.
    b = np.zeros(size)
    mu = y.mean()
    b[m] = math.log(mu/(1-mu)) if prop else math.log(mu)
    for step in range(60):
        eta = linear(X,b)
        pred = 1/(1+np.exp(-eta)) if prop else np.exp(eta)
        w = pred*(1-pred) if prop else pred
        grad = reg*b
        h = np.diag(reg)
        r = pred-y
        wz = z*w[:,None]
        h[m:,m:] += z.T@wz
        grad[m:] += z.T@r
        for i in cats.T:
            grad[:m] += np.bincount(i,weights=r,minlength=m)
            for j in cats.T:
                np.add.at(h,(i,j),w)
            for j,col in enumerate(wz.T):
                h[:m,m+j] += np.bincount(i,weights=col,minlength=m)
        h[m:,:m] = h[:m,m:].T
        # La referencia de equipo nuevo nunca se estima.
        if np.any(cats==0):
            raise ValueError('Falta club en el diseño de entrenamiento')
        if np.max(np.abs(grad)) < 1e-7:
            return b,step
        delta = np.linalg.solve(h,grad)
        # Acotar el desplazamiento sobre el predictor para dar estabilidad a los conteos raros.
        b -= delta/max(1.,float(np.max(np.abs(linear(X,delta))))/1.5)
    raise ArithmeticError('No convergió el ajuste')


def train(games,target,blocks):
    if any(g['y']!=2023 for g in games):
        raise ValueError('Solo se puede entrenar en 2023/24')
    meta,X = design(games,blocks)
    prop = target=='posesion'
    response = np.asarray([g['actual'][target] for g in games],float).reshape(-1)
    if prop:
        response /= 100
    for lam in GRID:
        b,steps = solve(X,response,lam,prop)
        yield dict(**meta,objetivo=target,lambda_l2=lam,n=len(games),coef=b.tolist(),pasos=steps)


def predict(model,games):
    if not games:
        return np.empty((0,2))
    _,X = design(games,model['bloques'],model)
    eta = linear(X,np.asarray(model['coef'])).reshape(-1,2)
    if model['objetivo']=='posesion':
        pair = 1/(1+np.exp(-eta))
        return 100*pair/pair.sum(1,keepdims=True)
    return np.exp(eta)


def score_metrics(rates,obs):
    exact = (rates-obs*np.log(rates)).sum(1)+np.array([
        math.lgamma(a+1)+math.lgamma(b+1) for a,b in obs])
    # Cola numérica despreciable, con comprobación explícita antes de normalizar.
    axis = np.arange(50)
    lgamma = np.array([math.lgamma(k+1) for k in axis])
    pmf = np.exp(-rates[:,:,None]+np.log(rates[:,:,None])*axis-lgamma)
    if not np.allclose(pmf.sum(2),1,rtol=0,atol=1e-12):
        raise ValueError('Matriz insuficiente')
    pmf /= pmf.sum(2,keepdims=True)
    h,a = pmf[:,0],pmf[:,1]
    probs = np.column_stack([(h[:,1:]*a.cumsum(1)[:,:-1]).sum(1),(h*a).sum(1),
                             (a[:,1:]*h.cumsum(1)[:,:-1]).sum(1)])
    if not np.allclose(probs.sum(1),1,rtol=0,atol=1e-12):
        raise ValueError('1X2 inválido')
    truth = (1-np.sign(obs[:,0]-obs[:,1])).astype(int)
    onehot = np.eye(3)[truth]
    sign = dict(logloss=float(-np.log(probs[np.arange(len(obs)),truth]).mean()),
                rps=float(np.mean(((probs-onehot).cumsum(1)[:,:2])**2)),
                aciertos=int((probs.argmax(1)==truth).sum()))
    # Las tres mejores combinaciones están entre los tres máximos de cada marginal.
    hi,ai = [np.argsort(-vals,kind='stable')[:,:3] for vals in (h,a)]
    ids = (hi[:,:,None]*50+ai[:,None,:]).reshape(-1,9)
    w = np.take_along_axis(h,hi,1)[:,:,None]*np.take_along_axis(a,ai,1)[:,None,:]
    order = np.lexsort((ids,-w.reshape(-1,9)),axis=1)[:,:3]
    top = np.take_along_axis(ids,order,1)
    hit = ((obs[:,0,None]==top//50)&(obs[:,1,None]==top%50))
    return dict(signo=sign,marcador=dict(logloss=float(exact.mean()),
                top1=int(hit[:,0].sum()),top3=int(hit.any(1).sum())))


def measure(k,pred,obs):
    scores = dict(mae=float(abs(pred-obs).mean()),
                  aciertos=int((np.floor(pred+.5)==np.floor(obs+.5)).sum()),
                  equipos=int(obs.size))
    out = {k:scores}
    if k=='goles':
        out.update(score_metrics(pred,obs))
    return out
