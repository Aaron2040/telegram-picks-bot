"""X7.3-C1. Enrutador fijo de medias por equipo. No recibe etiquetas ni escribe sellos."""
from dataclasses import dataclass
import numpy as np

VERSION = 'X7.3-C1'
TARGETS = ('faltas', 'fueras', 'paradas', 'posesion')


@dataclass(frozen=True)
class Forecast:
    means: np.ndarray
    specialist: np.ndarray
    dispersion: np.ndarray
    limited: np.ndarray


def combine(base, raw, alpha, fields):
    """Entradas de forma partido × equipo × campo. Las demás salidas vienen de V2.

    La máscara identifica las distribuciones que reemplazan a V2. Una dispersión
    NaN indica que no se usa NB2 (incluido el caso de posesión).
    """
    means = np.array(base, dtype=float, copy=True)
    raw = np.asarray(raw, dtype=float)
    alpha = np.asarray(alpha, dtype=float)
    if (means.ndim != 3 or means.shape[1:] != (2, len(fields)) or raw.shape != means.shape
            or alpha.shape != means.shape[::2] or len(set(fields)) != len(fields)):
        raise ValueError('Dimensiones o campos incompatibles')
    used = np.zeros(alpha.shape, dtype=bool)
    dispersion = np.full_like(alpha, np.nan)
    for name in TARGETS:
        j = fields.index(name)
        valid = np.isfinite(raw[:,:,j]).all(1)
        if name != 'posesion':
            valid &= np.isfinite(alpha[:,j]) & (alpha[:,j] >= 0)
            dispersion[valid,j] = alpha[valid,j]
        if np.any(raw[valid,:,j] < 0):
            raise ValueError('Cantidad negativa')
        means[valid,:,j] = raw[valid,:,j]
        used[:,j] = valid
    saves, shots = fields.index('paradas'), fields.index('arco')
    ceiling = means[:,::-1,shots]
    if not np.isfinite(ceiling[used[:,saves]]).all():
        raise ValueError('Faltan tiros al arco de V2')
    limited = used[:,saves,None] & (means[:,:,saves] > ceiling)
    means[:,:,saves] = np.where(limited, ceiling, means[:,:,saves])
    possession = fields.index('posesion')
    if not np.allclose(means[used[:,possession],:,possession].sum(1), 100., atol=1e-6):
        raise ValueError('Posesión no normalizada')
    return Forecast(means, used, dispersion, limited)
