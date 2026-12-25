"""R1.1. Proyección de marcadores prepartido, sin acceso a resultados ni al registro."""
from dataclasses import dataclass
import numpy as np
from .. import capas as c

VERSION = "R1.1"
SIZE = 100_000
MARGIN = 1.0000001
TOL = 1e-12
LABEL = c.MASK.ravel()
OVER = c.AX[:,None]+c.AX[None,:] >= 3
BOTH = (c.AX[:,None]>0) & (c.AX[None,:]>0)


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def signs(grid):
    return np.bincount(LABEL, grid.ravel(), minlength=3)


def _projection(log_base, first, weights, x):
    """Proyección para un multiplicador por signo y su jacobiano por bloques."""
    log_tilt = log_base + x[LABEL]
    values = np.exp(log_tilt)
    # Tras las primeras tres, las celdas no tienen restricciones entre sí.
    # En orden descendente de su valor libre se recortan al mismo techo.
    rest = log_tilt.copy()
    rest[first] = -np.inf
    order = np.concatenate([first, np.argsort(-rest, kind="stable")[:-3]])
    pool = []
    for rank, idx in enumerate(order):
        w = weights[idx]
        z = log_tilt[idx] - np.log(w)
        if rank >= 3 and z <= pool[-1][2]:
            break
        pool.append(([idx],w,z))
        while len(pool)>1 and pool[-2][2] < pool[-1][2]:
            bb,wb,zb = pool.pop()
            aa,wa,za = pool.pop()
            pool.append((aa+bb, wa+wb, (wa*za+wb*zb)/(wa+wb)))
    correction = np.zeros((3,3))
    for ids,_,mean in pool:
        if len(ids)==1:
            continue
        values[ids] = np.exp(mean)*weights[ids]
        mass = np.bincount(LABEL[ids],values[ids],minlength=3)
        correction += np.outer(mass,mass)/mass.sum()-np.diag(mass)
    groups = np.bincount(LABEL,values,minlength=3)
    return values, groups, np.diag(groups)+correction


def unify(base, target):
    """Minimiza KL(Q || base) con masas del 1X2 y tres precedencias ya conocidas."""
    base = np.asarray(base, dtype=float)
    target = np.asarray(target, dtype=float)
    for x, shape in ((base,c.MASK.shape),(target,(3,))):
        check(x.shape==shape and np.isfinite(x).all() and x.min()>0 and abs(x.sum()-1)<TOL,
              "Distribución de entrada inválida")
    order = np.argsort(-base.ravel(),kind="stable")[:3]
    weights = np.ones(base.size)
    weights[order] = MARGIN**np.arange(3,0,-1)
    log_base = np.log(base.ravel())
    x = np.log(target/signs(base))
    for iteration in range(60):
        y, mass, jac = _projection(log_base,order,weights,x)
        diff = target-mass
        err = max(abs(diff))
        if err < 1e-14:
            grid = y.reshape(base.shape)
            check(abs(grid.sum()-1)<TOL and grid.min()>0,"Matriz inválida")
            check(c.leading(grid,3)==c.leading(base,3),"No se preservó el orden")
            return grid, iteration
        step = np.linalg.solve(jac,diff)
        # Newton amortiguado para cambios en las restricciones activas.
        for k in range(26):
            trial = x + step*(.5**k)
            if not np.isfinite(trial).all() or max(abs(trial))>450:
                continue
            _, tested, _ = _projection(log_base,order,weights,trial)
            if max(abs(tested-target)) < err:
                x = trial
                break
        else:
            break
    raise ArithmeticError("No se pudo satisfacer el 1X2 y el orden de las celdas")


def events(grid):
    over, both = float(grid[OVER].sum()), float(grid[BOTH].sum())
    return dict(mas25=over,menos25=1-over,ambos=both,no_ambos=1-both)


@dataclass(frozen=True)
class Forecast:
    grid: np.ndarray
    iterations: int

    @classmethod
    def build(cls, mu, raw):
        grid,steps = unify(c.poisson(mu),c.calibrated(raw))
        grid.flags.writeable = False
        return cls(grid,steps)

    def panel(self):
        top = [dict(local=h,visita=a,probabilidad=float(self.grid[h,a]))
               for h,a in c.leading(self.grid,5)]
        means = [float(self.grid.sum(axis=ax)@c.AX) for ax in (1,0)]
        return dict(version=VERSION,probabilidad=signs(self.grid).tolist(),marcadores=top,
                    goles=means,**events(self.grid))

    def draws(self, seed, size=SIZE):
        check(0<size<=SIZE,"Fuera del presupuesto de simulación")
        return c.draw(self.grid,seed,size)

    def scene(self, seed, number, estimate):
        """Acceso a un escenario por número. El marcador sale de Q y los demás
        conteos usan las tasas auxiliares de V2 con los goles ya muestreados."""
        check(isinstance(number,int) and 1<=number<=SIZE,"Escenario fuera de rango")
        rng = np.random.default_rng(seed)
        rng.bit_generator.advance(number-1)
        cdf = self.grid.ravel().cumsum()
        cdf[-1] = 1.
        index = int(np.searchsorted(cdf,rng.random(),side="right"))
        goals = np.array(divmod(index,len(c.AX)),int)
        mu = np.asarray(estimate,float)
        check(mu.ndim==2 and mu.shape[0]==2 and mu.shape[1]>=10 and np.isfinite(mu[:,:10]).all(),
              "Faltan las tasas auxiliares")
        rng = np.random.default_rng([seed,6,number])
        v = np.zeros((2,10),int)
        v[:,0] = goals
        v[:,2] = goals+rng.poisson(np.maximum(0,mu[:,2]-mu[:,0]))
        extra = rng.poisson(np.maximum(0,mu[:,1]-mu[:,2]))
        v[:,1] = v[:,2]+extra
        v[:,8] = rng.binomial(extra,np.clip(mu[:,8]/np.maximum(.0001,mu[:,1]-mu[:,2]),0,1))
        v[:,9] = v[::-1,2]-v[::-1,0]
        v[:,3:8] = rng.poisson(mu[:,3:8])
        return v
