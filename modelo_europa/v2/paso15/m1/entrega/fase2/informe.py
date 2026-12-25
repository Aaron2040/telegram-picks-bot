"""Informe derivado. Nunca escribe en registros de V2 ni reestima las predicciones."""
from collections import defaultdict, Counter
import csv
import hashlib
import io
import json
import math
import uuid

import fuente
from lectura import r, PL, RHO, VERSION, np, STEP
from modelo_europa.v2.paso15 import capas, protocolo

GROUPS = ('principal', 'desfasada', 'cercana')


def classify(item, base):
    captured = r.parse(item['captura'])
    issued = r.parse(item['emitido'])
    v = r.parse(base['emitido'])
    cal = r.parse(base['V2_cal']['emitido'])
    start = r.parse(base['inicio'])
    if (tuple(item['partido']) != tuple(base['partido']) or r.parse(item['inicio']) != start
            or not captured <= issued < start or not v <= cal < start):
        return ()
    groups = []
    if captured.replace(second=0, microsecond=0) == v.replace(second=0, microsecond=0) and issued <= v:
        groups.append('principal')
    else:
        groups.append('desfasada')
    if (start-captured).total_seconds() <= 1800:
        groups.append('cercana')
    return tuple(groups)


def select(items, base):
    chosen = {}
    for item in sorted(items, key=lambda x: (x['captura'], x['emitido'])):
        if not item['M1']:
            continue
        for group in classify(item, base):
            if group == 'cercana' or group not in chosen:
                chosen[group] = item
    return chosen


def metrics(p, top, z, y):
    sign = 0 if y[0] > y[1] else 1 if y[0] == y[1] else 2
    ranks = [(t['local'], t['visita']) for t in top[:3]]
    if max(y) >= len(z) or min(y) < 0:
        raise ValueError('Resultado fuera de soporte')
    return dict(top1=int(ranks[0] == y), top3=int(y in ranks), signo=int(int(np.argmax(p)) == sign),
                ll_marcador=-math.log(max(z[y[0]][y[1]], 1e-15)),
                ll_1x2=-math.log(max(p[sign], 1e-15)),
                rps=((p[0]-int(sign == 0))**2 + (p[0]+p[1]-int(sign <= 1))**2)/2)


def paired(base, item, y):
    m, v = item['M1'], base['V2']
    vgrid = capas.poisson([t[0] for t in v['estimacion']])
    if capas.leading(vgrid, 3) != [(t['local'], t['visita']) for t in v['marcadores'][:3]]:
        raise ValueError('Matriz de V2 no reproducible')
    a = metrics(m['probabilidad'], m['marcadores'], m['matriz'], tuple(y))
    b = metrics(base['V2_cal']['probabilidad'], v['marcadores'], vgrid, tuple(y))
    return a, b, dict(id=base['id'], fecha=base['inicio'][:10],
                      dif=a['ll_1x2']-b['ll_1x2'], top=a['top3']-b['top3'])


def summary(pairs, principal):
    result = dict(n=len(pairs), M1=None, V2=None, ic95=None, estado='pendiente' if principal else 'descriptivo')
    if pairs:
        for i, name in enumerate(('M1','V2')):
            result[name] = {key:sum(x[i][key] for x in pairs)/len(pairs) for key in pairs[0][i]}
    if principal:
        result.update(protocolo.verdict([x[2] for x in pairs]))
    return result


def detail(base, group, item, y, source):
    lg, day, week, home, away = base['partido']
    row = dict(liga=lg, fecha=day, jornada=week, local=home, visita=away,
               inicio_utc=base['inicio'], v2_utc=base['emitido'], v2_cal_utc=base['V2_cal']['emitido'],
               grupo=group, fuente=source, resultado='' if y is None else '%d-%d' % tuple(y))
    def put(name, signs, top):
        for label, value in zip(('1','x','2'), signs):
            row[name+'_p_'+label] = value
        for i, score in enumerate(top[:3], 1):
            row[f'{name}_top{i}'] = f"{score['local']}-{score['visita']}"
            row[f'{name}_p_top{i}'] = score['probabilidad']
    put('V2', base['V2_cal']['probabilidad'], base['V2']['marcadores'])
    if item:
        raw = item['precios']
        t = r.parse(item['captura'])
        row.update(captura_utc=item['captura'], m1_utc=item['emitido'], actualizacion_utc=item['actualizacion'],
                   revision=item['revision'], segundos_vs_base=(t-r.parse(base['emitido'])).total_seconds(),
                   segundos_vs_cal=(t-r.parse(base['V2_cal']['emitido'])).total_seconds(),
                   segundos_hasta_inicio=(r.parse(base['inicio'])-t).total_seconds(),
                   casas_1x2=len(raw['uno']), casas_25=len(raw['total']), ofertas_exacto=len(raw['exactos']),
                   exactos_con_etiqueta=sum(bool(x['etiqueta']) for x in raw['exactos']))
        if item['M1']:
            m = item['M1']
            row.update(rho=m['rho'], residuo=m['residuo'], residuo_alto=int(m['alto']))
            put('M1', m['probabilidad'], m['marcadores'])
    return row


def report():
    by_key = defaultdict(list)
    stamps = {}
    for file in sorted((fuente.PRIVATE/'lotes').glob('*.json')):
        batch = json.loads(file.read_bytes())
        meta = batch['datos']
        if batch['version'] != VERSION or batch['rho'] != RHO:
            raise ValueError('Versión distinta')
        stamps[meta['lote']] = dict(sha256=meta['sha256'], fuente=meta['fuente'], captura=meta['capturado'],
                                    revision=meta['revision'], publicado=meta['publicado'])
        for item in batch['filas']:
            if item['fuente'] != meta['fuente'] or item['captura'] != meta['capturado']:
                raise ValueError('Trazabilidad inconsistente')
            by_key[tuple(item['partido'])].append(item)
    bases = r.wide(r.records())
    agenda = r.calendar()
    finals = json.loads((r.lotes()[-1]/'finales.json').read_bytes()) if r.lotes() else {}
    at = r.now()
    counts = {lg:Counter() for lg in r.FOLDERS.values()}
    rows, pairs = [], defaultdict(list)
    waiting = set(by_key)-{tuple(b['partido']) for b in bases.values()}
    for b in sorted(bases.values(), key=lambda v: (v['inicio'], v['partido'])):
        k = tuple(b['partido'])
        lg = k[0]
        cover = counts[lg]
        cover['v2'] += 1
        y = finals.get(b['id'])
        if ('V2_cal' not in b or b['V2']['version'] != 'V2-combinada-paso14'
                or b['V2_cal']['version'] != 'V2-T080' or b['V2']['hasta'] >= k[1]
                or (y is None and agenda.get(k) != b['inicio'])
                or (y is not None and at <= r.parse(b['inicio']))):
            cover['revisar'] += 1
            continue
        provider = fuente.OM if lg == PL else fuente.FD
        options = [t for t in by_key[k] if t['fuente'] == provider and classify(t, b)]
        chosen = select(options, b)
        if not chosen:
            cover['sin_m1'] += 1
            rows.append(detail(b, 'sin_m1', options[0] if options else None, y, provider if options else ''))
            continue
        cover['con_m1'] += 1
        for group, item in chosen.items():
            cover[group] += 1
            rows.append(detail(b, group, item, y, provider))
            if y is not None:
                pairs[provider, group].append(paired(b, item, y))
    result = dict(corte=r.iso(at), version=VERSION, rho=RHO, fuentes=stamps,
                  esperando_v2=len(waiting), cobertura=counts,
                  comparaciones={source:{group:summary(pairs[source, group], group=='principal')
                                 for group in GROUPS} for source in (fuente.OM, fuente.FD)})
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    dest = fuente.PRIVATE/'informes'/uuid.uuid4().hex
    dest.mkdir(parents=True)
    payload = buf.getvalue().encode('utf8')
    result['sha256_partidos'] = hashlib.sha256(payload).hexdigest()
    (dest/'partidos.csv').write_bytes(payload)
    (dest/'resumen.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
                                     encoding='utf8', newline='\n')
    print('Cobertura Premier', dict(counts[PL]), 'pendientes de vínculo', len(waiting))
    print('Informe local', dest.relative_to(fuente.HERE))
    return dest
