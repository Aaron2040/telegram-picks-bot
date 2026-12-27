"""Proyecta solo encuentros nuevos con la receta congelada de X7.3-C1."""
import json
from collections import defaultdict
import numpy as np
from ..x73 import especialistas as s, progresivo as p
from ..x6.motor import identity
from .modelo import combine, TARGETS

INDICES = tuple(s.FIELDS.index(t) for t in TARGETS)


def historical():
    keys, y = p.load_inputs()
    return [[list(k), clean(z)] for k, z in zip(keys, y, strict=True)]


def clean(values):
    return np.where(np.isfinite(values), values, None).tolist()


def history(frozen, games, extras, before):
    data = {tuple(k): np.asarray(y, float) for k, y in frozen}
    last = max(k[0] for k in data)
    for g in games:
        if not (last < g['fecha'] < before and g.get('real') and g['liga'] in s.source.CODE):
            continue
        key = identity(g)
        extra = extras.get(g['key'], {})
        if extra:
            s.check(identity(extra) == key, 'Otro encuentro en datos adicionales')
        y = np.full((2, len(s.FIELDS)), np.nan)
        y[:, :10] = np.asarray(g['real'], float)[:, :10]
        for j, name in enumerate(('posesion', 'bandas'), 10):
            val = extra.get(name, {}).get('real')
            if val is not None:
                y[:, j] = val
        if key in data:
            np.testing.assert_equal(data[key], y)
        data[key] = y
    return data


def project(data, keys, base):
    """Ningún pendiente pasa a la memoria de características de otro partido."""
    past = sorted(data)
    y = np.stack([data[k] for k in past])
    s.check(max(k[0] for k in past) < min(k[0] for k in keys), 'Historial futuro')
    s.check({k[1] for k in past} == set(s.source.CODE.values()), 'Ligas incompletas')
    days = np.array([s.source.day(k[0]) for k in past])
    weeks = np.array([k[2] for k in past])
    raw = np.full_like(base, np.nan)
    alpha = np.full((len(keys), len(s.FIELDS)), np.nan)
    details = [{} for k in keys]
    config = json.loads((s.HERE/'ajuste.json').read_bytes())['especialistas']
    # Cada fecha de salida se añade al final, sin resultados de ese día.
    for when in sorted({k[0] for k in keys}):
        ids = [i for i,k in enumerate(keys) if k[0] == when]
        all_keys = past + [keys[i] for i in ids]
        values = np.concatenate([y, np.full_like(base[ids], np.nan)])
        X, cuts = s.features(all_keys, np.full(len(all_keys), 2026), values)
        groups = defaultdict(list)
        for i, (end, week) in zip(ids, cuts[len(past):], strict=True):
            s.check(end < when and week < keys[i][2], 'Fecha o jornada no anterior')
            details[i].update(hasta=end, jornada=int(week))
            groups[keys[i][2]].append(i)
        for j in INDICES:
            name = s.FIELDS[j]
            if j in s.HIST:
                spec = config[name]
                path = s.PRIVATE/'historicos'/(name+'.txt')
                s.check(s.digest(path) == spec['sha256'], 'Modelo histórico distinto')
                model = s.lgb.Booster(model_file=str(path))
                raw[ids,:,j] = s.predict(model, X[len(past):,:,j])
                alpha[ids,j] = spec['alpha'] or 0.
                continue
            valid = np.isfinite(y[:,:,j]).all(1)
            for week, batch in groups.items():
                train = p.eligible(s.source.day(when), week, days, weeks, valid)
                if len(train) < 100:
                    continue
                split = days[train[int(.7*len(train))]]
                early, late = train[days[train]<split], train[days[train]>=split]
                a = 0.
                if len(early)>=20 and len(late)>=10:
                    m = s.train(X[early,:,j], y[early,:,j], j)
                    a = s.dispersion(y[late,:,j], s.predict(m, X[late,:,j]))
                model = s.train(X[train,:,j], y[train,:,j], j)
                target = [len(past)+ids.index(i) for i in batch]
                raw[batch,:,j] = s.predict(model, X[target,:,j])
                alpha[batch,j] = a
                for i in batch:
                    details[i][name] = dict(n=len(train), hasta=past[train[-1]][0],
                                            jornada=int(weeks[train].max()))
    raw[:,:,10] *= 100/raw[:,:,10].sum(1, keepdims=True)
    return combine(base, raw, alpha, s.FIELDS), details
