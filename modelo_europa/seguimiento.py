"""Congelar cada versión antes de la fecha de juego y evaluarla al finalizar."""
from datetime import datetime, timezone
import json
import numpy as np
if __package__:
    from .fuentes_recientes import write
else:
    from fuentes_recientes import write

EXTRA = ('hibrido', 'movil', 'duelo', 'copas')


def _probabilities(values):
    p = np.asarray(values, dtype=float)
    if (p.shape != (3,) or not np.isfinite(p).all() or (p < 0).any()
            or (p > 1).any() or not np.isclose(p.sum(), 1, atol=1e-6, rtol=0)):
        return None
    return p


def _freeze(entry, label, projection, day, stamp):
    previous = entry.get(label)
    if previous is not None and 'probs' in previous:
        return
    p = _probabilities(projection.get('probabilidad'))
    if p is None:
        return
    if previous is None:
        previous = dict(fecha=day, scores=[[v['local'], v['visita']] for v in projection['marcadores']],
                        sign=int(np.argmax(p)),
                        estimates=np.array(projection['estimacion']).sum(0).round(5).tolist())
        entry[label] = previous
    # En pronósticos antiguos se conserva la selección original y se fecha el complemento.
    previous.update(probs=p.tolist(), guardado=stamp)


def _metrics(a, rows, label):
    errors, losses, ranked = [], [], []
    counts = dict(n=0, top1=0, top3=0, signo=0)
    for entry in rows:
        if label not in entry:
            continue
        item = entry[label]
        final = np.asarray(entry['final'])
        score = final[:, 0].tolist()
        sign = int(a.result(final[:, 0]))
        counts['n'] += 1
        counts['top1'] += int(score == item['scores'][0])
        counts['top3'] += int(score in item['scores'][:3])
        counts['signo'] += int(item['sign'] == sign)
        errors.append(abs(final.sum(0) - item['estimates']))
        p = _probabilities(item.get('probs'))
        if p is not None:
            losses.append(-np.log(max(p[sign], 1e-15)))
            ranked.append(np.mean((p.cumsum()[:2] - (np.arange(2) >= sign))**2))
    counts.update(mae=np.mean(errors, axis=0).round(3).tolist() if errors else None,
                  n_probs=len(losses),
                  logloss=float(np.mean(losses)) if losses else None,
                  rps=float(np.mean(ranked)) if ranked else None)
    return counts


def record(a, out):
    root = a.OUT.parent
    ledger = root / ('seguimiento_' + a.SEASON + '.json')
    if a.OUT.name.startswith('candidato_'):
        ledger = ledger.with_suffix('.candidato.json')
    known = json.loads(ledger.read_bytes()) if ledger.exists() else {}
    version = 'ajustado' if out.get('ajuste_marcador', {}).get('goles') else 'nuevo'
    labels = dict(original='original', nuevo=version, **{k: k for k in EXTRA})
    today = str(a.TODAY)
    stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
    played = set()
    for f in a.FOLDERS:
        for row in a.read(f, 'results'):
            k = a.identity(f, row)
            key = '|'.join((a.FOLDERS[f], *k))
            played.add(key)
            if key not in known or k[0] > today:
                continue
            entry = known[key]
            if not entry['fecha'] < k[0]:
                continue
            values = a.values(row)
            if np.isfinite(values).all():
                entry['final'] = values.astype(int).tolist()

    for g in out['games']:
        key = '|'.join(a.matchkey(g))
        # Si no se conoce la hora de inicio, se cierra al empezar el día UTC.
        if (g['real'] is not None or g['fecha'] <= today or key in played
                or 'final' in known.get(key, {})):
            continue
        entry = known.setdefault(key, {'fecha': today})
        for label, projection in [(version, g), ('original', g.get('base')), *((k, g.get(k)) for k in EXTRA)]:
            if projection:
                _freeze(entry, label, projection, today, stamp)

    paired = [r for r in known.values() if version in r and 'original' in r]
    finals = [r for r in known.values() if 'final' in r]
    common = [r for r in finals if all(_probabilities(r.get(k, {}).get('probs')) is not None
                                        for k in labels.values())]
    metrics = dict(guardados=len(paired), n=sum('final' in r for r in paired), version=version)
    metrics.update({key: _metrics(a, finals, label) for key, label in labels.items()})
    metrics['comunes'] = dict(n=len(common), **{key: _metrics(a, common, label) for key, label in labels.items()})
    write(ledger, known)
    out['seguimiento'] = metrics
    report=root/'evaluacion_temporal.json'
    if a.SEASON=='2627' and report.exists():
        stats=json.loads(report.read_bytes())
        prev=root/'ronda1_evaluacion_temporal.json'
        if prev.exists():
            prior=json.loads(prev.read_bytes())
            for scope in ['fijos']:
                stats[scope]['inicial']=prior[scope]['nuevo']
        stats.pop('porLiga',None)
        out['evaluacion']=stats
