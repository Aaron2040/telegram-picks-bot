"""Receta X9.1. La previsión solo acepta dos intensidades y la receta fija."""
import numpy as np
from scipy.special import gammaln, betaln, expit, xlogy
from scipy.optimize import minimize

GRID = (0., .005, .01, .025, .05, .10, .20)
HOME, AWAY = np.indices((24,24))
TOTAL = HOME+AWAY


def log_total(n, s, b, alpha):
    mu = s*np.exp(b[0]+b[1]*np.log(s/2.7))
    if alpha == 0:
        return xlogy(n,mu)-mu-gammaln(n+1)
    size = 1./alpha
    return (gammaln(n+size)-gammaln(size)-gammaln(n+1)
            -size*np.log1p(mu/size)+n*(np.log(mu)-np.log(mu+size)))


def log_share(k, n, s, r, c, delta):
    p = expit(r+c[0]+c[1]*r+c[2]*r*np.log((n+1)/(s+1)))
    comb = gammaln(n+1)-gammaln(k+1)-gammaln(n-k+1)
    if delta == 0:
        return comb+xlogy(k,p)+xlogy(n-k,1-p)
    a,b = p/delta,(1-p)/delta
    return comb+betaln(k+a,n-k+b)-betaln(a,b)


def optimize(stage, size):
    results=[]
    for dispersion in GRID:
        def loss(beta):
            return -float(stage(beta,dispersion).sum())+6*float(beta@beta)
        opt = minimize(loss,np.zeros(size),method='L-BFGS-B',bounds=[(-1.,1.)]*size,
                       options={'ftol':1e-12,'maxiter':500})
        if not opt.success or not np.isfinite(opt.fun):
            raise ValueError(str(opt.message))
        results.append(dict(dispersion=dispersion,coef=opt.x.tolist(),cost=float(opt.fun)))
    return min(results,key=lambda x:(x['cost'],x['dispersion']))


def fit(mu, y):
    if (mu.shape!=y.shape or mu.ndim!=2 or mu.shape[1]!=2 or
        not np.isfinite(mu).all() or not (mu>0).all() or not np.isfinite(y).all()
        or (y<0).any() or (y!=np.floor(y)).any()):
        raise ValueError('Datos de entrenamiento no válidos')
    s,r = mu.sum(1),np.log(mu[:,0]/mu[:,1])
    n,k = y.sum(1),y[:,0]
    return dict(total=optimize(lambda b,a:log_total(n,s,b,a),2),
                reparto=optimize(lambda c,d:log_share(k,n,s,r,c,d),3))


def predict(mu, params):
    h,a = mu
    if min(h,a)<=0 or not np.isfinite([h,a]).all():
        raise ValueError('Intensidades ausentes')
    s,r = h+a,np.log(h/a)
    b,c = params['total'],params['reparto']
    mat = np.exp(log_total(TOTAL,s,b['coef'],b['dispersion']) +
                 log_share(HOME,TOTAL,s,r,c['coef'],c['dispersion']))
    mass = mat.sum()
    if not (0 < mass <= 1+1e-10) or not (mat>=0).all():
        raise ValueError('Matriz de marcadores no válida')
    return mat/mass, max(0.,1.-float(mass))
