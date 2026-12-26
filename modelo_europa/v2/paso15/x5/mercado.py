"""M1 vectorizado, adaptado del desarrollo congelado de m1-mercado."""
import numpy as np

N = 13
H, A = np.indices((N, N))
MASKS = np.array([H > A, H == A, H < A, H + A > 2], float)
FACT = np.cumprod(np.r_[1.0, np.arange(1, N)])


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def matrices(x, rho):
    # Vectorización de mercado.matriz. Invalidar los pasos de prueba fuera del dominio.
    h, a = np.exp(x).T
    k = np.arange(N)
    def pmf(v):
        return np.exp(-v[:, None]) * v[:, None]**k / FACT
    z = pmf(h)[:, :, None] * pmf(a)[:, None, :]
    z[:, 0, 0] *= 1 - h*a*rho
    z[:, 0, 1] *= 1 + h*rho
    z[:, 1, 0] *= 1 + a*rho
    z[:, 1, 1] *= 1 - rho
    bad = (z < 0).any(axis=(1, 2))
    z[bad] = np.nan
    return z / z.sum((1, 2), keepdims=True)


def fit(odds, rho):
    # Mismos objetivos, diferencias finitas, pasos y tolerancias que mercado.ajustar.
    values = np.asarray(odds, float)
    check(values.ndim == 2 and values.shape[1] == 5 and np.isfinite(values).all()
          and (values > 1).all(), 'Mercados incompletos')
    u = 1/values
    target = np.column_stack((u[:, :3]/u[:, :3].sum(1)[:, None],
                              u[:, 3]/u[:, 3:].sum(1)))
    x = np.tile(np.log([1.4, 1.1]), (len(u), 1))
    lam = np.full(len(u), 1e-3)
    idx = np.arange(len(u))
    def totals(z):
        return z.reshape(-1, N**2) @ MASKS.reshape(4, -1).T
    for _ in range(60):
        if not len(idx):
            break
        v = x[idx]
        base = totals(matrices(v, rho))
        r = base-target[idx]
        j = np.stack([(totals(matrices(v+d, rho))-base)/1e-6
                      for d in np.eye(2)*1e-6], axis=2)
        t = j.transpose(0, 2, 1)
        step = np.linalg.solve(t@j+lam[idx, None, None]*np.eye(2), -t@r[:, :, None])[:, :, 0]
        post = totals(matrices(v+step, rho))-target[idx]
        better = (post**2).sum(1) < (r**2).sum(1)
        x[idx[better]] += step[better]
        lam[idx] *= np.where(better, 1/3, 10)
        idx = idx[np.abs(step).max(1) >= 1e-9]
    z = matrices(x, rho)
    check(np.isfinite(z).all() and (z >= 0).all(), 'Ajuste inadmisible')
    return np.exp(x), z, abs(totals(z)-target).max(1)
