"""X5.1. Selección por estadística, marcador y signo independientes."""
import numpy as np

FIELDS = ('Goles','Remates','Al arco','Córners','Faltas','Amarillas','Expulsiones',
          'Fueras de juego','Bloqueados','Paradas','Posesión','Saques de banda')
CORE = (0,1,2,3,4,7,8,9,10)


def routes(a,pool):
    """Se elige una fuente común para ambos equipos. La primera ruta es solo descriptiva."""
    s = np.stack(list(pool.values()),axis=1)
    y = a['y'][:,None]
    if s.shape != (len(y),len(pool),2,len(FIELDS)):
        raise ValueError('Dimensiones inesperadas')
    ok = np.isfinite(s).all(2)
    eligible = ok[:,0] & np.isfinite(y[:,0]).all(1)
    # Un experto sin valor vuelve a V2 tanto al seleccionar como al medir.
    s = np.where(ok[:,:,None],s,s[:,:1])
    hits = (np.floor(s+.5)==np.floor(y+.5)).sum(2)*eligible[:,None]
    err = np.where(eligible[:,None],abs(s-y).mean(2),0.)
    def pick(past,minimum):
        good = hits[past].sum(0)
        loss = err[past].sum(0)
        winners = np.where(good==good.max(0),loss,np.inf).argmin(0)
        winners[eligible[past].sum(0)<minimum] = 0
        return winners
    fixed = pick(np.ones(len(s),bool),1)
    progressive = np.zeros((len(s),len(FIELDS)),int)
    last = np.zeros(len(s),int)
    d,lg,w = a['d'],a['lg'],a['w']
    for day,league,week in sorted(set(zip(d,lg,w))):
        idx = (d==day)&(lg==league)&(w==week)
        past = (d<day)&((lg!=league)|(w<week))
        progressive[idx] = pick(past,100)
        last[idx] = d[past].max(initial=0)
    return fixed,progressive,last


def combine(pool,sources):
    """Solo requiere las fuentes nombradas en el catálogo y V2 para el respaldo."""
    out = pool['V2'].copy()
    sources = np.broadcast_to(sources,(len(out),len(FIELDS))).copy()
    for j in range(len(FIELDS)):
        for name in np.unique(sources[:,j]):
            values = pool[name][:,:,j]
            mask = (sources[:,j]==name)&np.isfinite(values).all(1)
            out[mask,:,j] = values[mask]
            sources[(sources[:,j]==name)&~mask,j] = 'V2'
    out[:,:,2] = np.minimum(out[:,:,2],out[:,:,1])
    if np.any(out<0) or not np.allclose(out[:,:,10].sum(1),100.,atol=.01):
        raise ValueError('Cantidades incoherentes')
    return out,sources


def poisson(mu):
    k = np.arange(1,24)
    factors = np.cumprod(np.concatenate((np.ones((*mu.shape,1)),mu[:,:,None]/k),2),2)
    factors /= factors.sum(2,keepdims=True)
    return factors[:,0,:,None]*factors[:,1,None,:]


def leading(grid):
    if not np.isfinite(grid).all() or (grid<0).any() or not np.allclose(grid.sum((1,2)),1):
        raise ValueError('Distribución incorrecta')
    rank = np.argsort(-grid.reshape(len(grid),-1),axis=1,kind='stable')[:,:5]
    return np.stack(divmod(rank,grid.shape[2]),axis=-1)


def assemble(a,ix,m1):
    base = poisson(a['s'][:,:,0])
    backup = poisson(a['backup'])
    np.testing.assert_equal(leading(base)[:,:3],a['top'])
    np.testing.assert_equal(leading(backup)[:,:3],a['backup3'])
    if len(set(ix))!=len(m1) or len(ix)!=len(m1) or np.any((ix<0)|(ix>=len(base))):
        raise ValueError('Emparejamiento M1 inválido')
    leading(m1)
    backup[ix] = 0
    backup[ix,:m1.shape[1],:m1.shape[2]] = m1
    return base,backup


def metrics(y,p,mat,s):
    if not np.isfinite(p).all() or (p<=0).any() or not np.allclose(p.sum(1),1,atol=1e-8):
        raise ValueError('Probabilidades inválidas')
    goals = y[:,:,0].astype(int)
    actual = (1-np.sign(goals[:,0]-goals[:,1])).astype(int)
    hit = (leading(mat)==goals[:,None]).all(2)
    i = np.arange(len(y))
    result = {'1X2':(p.argmax(1)==actual).astype(float),'Top 1':hit[:,0].astype(float),
              'Top 3':hit[:,:3].any(1).astype(float),'Top 5':hit.any(1).astype(float),
              'Log loss 1X2':-np.log(p[i,actual]),
              'RPS':np.square((p-np.eye(3)[actual]).cumsum(1)[:,:2]).mean(1),
              'Log loss marcador':-np.log(np.maximum(mat[i,goals[:,0],goals[:,1]],1e-15))}
    ok = np.isfinite(s+y).all(1)
    correct = np.where(ok,(np.floor(s+.5)==np.floor(y+.5)).mean(1),np.nan)
    result['Nueve estadísticas'] = correct[:,CORE].mean(1)
    for j,k in enumerate(FIELDS):
        result[k] = correct[:,j]
        result['MAE '+k] = np.where(ok[:,j],abs(s[:,:,j]-y[:,:,j]).mean(1),np.nan)
    return result


def summary(x,y,day,seed=2627):
    ok = np.isfinite(x)&np.isfinite(y)
    if not ok.any():
        return None
    x,y = x[ok],y[ok]
    dates,index = np.unique(day[ok],return_inverse=True)
    counts = np.bincount(index)
    delta = np.bincount(index,weights=y-x)
    n = len(dates)
    bounds = [0.,0.]
    if np.any(delta):
        rng = np.random.default_rng(seed)
        draw = rng.multinomial(n,np.full(n,1/n),size=10000)
        bounds = np.percentile((draw@delta)/(draw@counts),[2.5,97.5])
    return [len(x),n,x.mean(),y.mean(),(y-x).mean(),*bounds]
