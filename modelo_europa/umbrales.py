"""Probabilidad de la cifra de la tabla usando exactamente la muestra del modelo."""
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math

CACHE = Path(__file__).parent / 'salida' / 'umbrales_tabla.json'


def target(means, stat, side):
    value = sum(team[stat] for team in means) if side == 2 else means[side][stat]
    return math.floor(value + .5)


def signature(profile, n):
    # Nunca se incluye el resultado, solo parámetros del simulador y semilla.
    data = [profile['key'], profile.get('medias') or profile['estimacion'], n, 'tabla-v1']
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def table_counts(sample, means):
    import numpy as np
    counts = []
    for stat in range(sample.shape[2]):
        pair = sample[:, :, stat]
        for side in (0, 1, 2):
            v = pair.sum(axis=1) if side == 2 else pair[:, side]
            t = target(means, stat, side)
            counts.append([int(np.count_nonzero(v <= t)), int(np.count_nonzero(v >= t))])
    return counts


@lru_cache(maxsize=1)
def saved():
    try:
        return json.loads(CACHE.read_bytes())
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=1800)
def simulate_table(key, serialized_means, n):
    import numpy as np
    if __package__:
        from . import previa_sim as engine
    else:
        import previa_sim as engine
    means = json.loads(serialized_means)
    if n == engine.N:
        item = dict(key=key, estimacion=means)
        blocks = [table_counts(engine.block(item, i), means) for i in range(n // engine.BLOCK)]
        return np.sum(blocks, axis=0).tolist()
    sample = engine.simulate(np.asarray(means), int(key[1:]), n)
    return table_counts(sample, means)


def get_counts(profile, n, sim=None):
    means = profile.get('medias') or profile['estimacion']
    if sim is not None:
        if len(sim) != n:
            raise ValueError('La muestra no corresponde al desglose')
        return table_counts(sim, means)
    cached = saved().get(signature(profile, n))
    if cached is not None:
        return cached
    return simulate_table(profile['key'], json.dumps(means), n)


def build():
    """Genera la caché opcional. Ejecutar con python -m modelo_europa.umbrales."""
    from concurrent.futures import ThreadPoolExecutor
    from tools.admin_lab import snapshot
    data = json.loads(snapshot().read_bytes())
    profiles = [game['movil'] for game in data['games'] + data.get('historial', [])
                if game.get('movil', {}).get('desglose') and game['movil'].get('medias')]

    def one(p):
        n = p['desglose'][0]['n']
        return signature(p, n), get_counts(p, n)

    cache = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i, (key, hist) in enumerate(pool.map(one, profiles), 1):
            cache[key] = hist
            if i % 250 == 0:
                print(i, flush=True)
    tmp = CACHE.with_suffix('.tmp')
    tmp.write_text(json.dumps(cache, separators=(',', ':')), encoding='utf8')
    tmp.replace(CACHE)
    print(len(cache), 'perfiles', flush=True)


if __name__ == '__main__':
    build()
