"""M1. Reconstrucción del mercado previo. No estima rho ni consulta servicios."""
import numpy as np

N = 13
H, A = np.indices((N, N))
MASKS = np.array([H > A, H == A, H < A, H + A > 2], float)
FACT = np.cumprod(np.r_[1.0, np.arange(1, N)])


def _validar(cuotas, n=None):
    try:
        v = np.asarray(cuotas, float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Cuotas no numéricas") from exc
    if v.ndim != 1 or v.size not in (2, 3) or (n is not None and v.size != n):
        raise ValueError("Mercado incompleto o de dimensión incorrecta")
    if not np.isfinite(v).all() or (v <= 1).any():
        raise ValueError("Todas las cuotas deben ser finitas y mayores que 1")
    return v


def sin_margen(cuotas):
    p = 1 / _validar(cuotas)
    return p / p.sum()


def matriz(lh, la, rho=0.0):
    lh, la, rho = float(lh), float(la), float(rho)
    if not np.isfinite([lh, la, rho]).all() or min(lh, la) < 0:
        raise ValueError("Tasas o rho inválidos")
    k = np.arange(N)
    m = np.outer(np.exp(-lh) * lh**k / FACT, np.exp(-la) * la**k / FACT)
    m[0, 0] *= 1 - lh * la * rho
    m[0, 1] *= 1 + lh * rho
    m[1, 0] *= 1 + la * rho
    m[1, 1] *= 1 - rho
    if not np.isfinite(m).all() or (m < 0).any() or not m.sum() > 0:
        raise ValueError("Matriz no admisible para las tasas y rho")
    return m / m.sum()


def ajustar(c1x2, c_ou, rho=0.0):
    """c1x2=(local, empate, visita); c_ou=(más 2.5, menos 2.5)."""
    c1x2, c_ou = _validar(c1x2, 3), _validar(c_ou, 2)
    objetivo = np.r_[sin_margen(c1x2), sin_margen(c_ou)[0]]
    res = lambda x: (MASKS * matriz(*np.exp(x), rho)).sum((1, 2)) - objetivo
    x, lam = np.log([1.4, 1.1]), 1e-3
    for _ in range(60):
        r = res(x)
        J = np.column_stack([(res(x + d) - r) / 1e-6 for d in np.eye(2) * 1e-6])
        paso = np.linalg.solve(J.T @ J + lam * np.eye(2), -J.T @ r)
        if np.sum(res(x + paso) ** 2) < np.sum(r**2):
            x, lam = x + paso, lam / 3
        else:
            lam *= 10
        if np.abs(paso).max() < 1e-9:
            break
    return np.exp(x), matriz(*np.exp(x), rho), float(np.abs(res(x)).max())
