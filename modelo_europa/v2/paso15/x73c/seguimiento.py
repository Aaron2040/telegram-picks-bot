"""Seguimiento privado e idempotente. No importa ni publica paneles en la Mini App."""
import argparse
from collections import Counter
import numpy as np
from .. import registro as r, protocolo, diario
from ..corte_sellados import read, check, atomic, CACHE, x5
from .modelo import VERSION
from .proyeccion import clean, history, historical, project, identity, s
from .informe import report

HOME = r.REG.parent/'x73c'
HERE = s.HERE.parent/'x73c'
SLOTS = protocolo.PLACES.copy()
LIMIT = 300


def guard(states):
    check(len(SLOTS) == len(set(SLOTS)) == 3 and
          not any(state=='retador' and k not in SLOTS for k,state in states.items()),
          'No hay plaza para otro retador')


def fingerprint():
    files = ['CRITERIO.md','PROSPECTIVO.md','modelo.py','seguimiento.py','proyeccion.py','informe.py',
             '../x73/especialistas.py','../x73/progresivo.py','../x73/ajuste.json']
    return {f:x5.digest((HERE/f).read_bytes().replace(b'\r\n',b'\n')) for f in files}


def enroll(home):
    from .comparar import verify_source
    verify_source()
    check(s.digest(HERE/'modelo.py') == read(HERE/'huellas.json')['huellas']['modelo.py'],
          'Enrutador diferente')
    path = home/'historia.json'
    snapshot = historical()
    if not path.exists():
        x5.write_once(path, snapshot)
    check(s.digest(path)==x5.proof(snapshot), 'Historial diferente')
    x5.write_once(home/'reserva.json', dict(utc=r.iso(r.now()), cupo=3, plazas=SLOTS,
                  version=VERSION, meta=LIMIT, codigo=fingerprint(), historia=s.digest(path)))


def verify_registration(home, cfg):
    check(cfg['meta']==LIMIT and cfg['version']==VERSION
          and cfg['historia']==s.digest(home/'historia.json'), 'Reserva o historial modificados')
    if cfg['cupo']==3:
        check(cfg['plazas']==SLOTS and cfg['codigo']==fingerprint(), 'Receta distinta')
        return
    # La reserva inicial sigue intacta. Solo cambian control de plazas e informe.
    event = read(home/'criterio.json')
    amendment = read(home/'control_estadistico.json')
    check(cfg['cupo']==4 and cfg['plazas']==['R1.1','M1','X5.1',VERSION]
          and x5.proof(cfg)==event['reserva'] and event['cupo']==3 and event['plazas']==SLOTS
          and event['documento']==fingerprint()['CRITERIO.md']
          and amendment['criterio']==x5.proof(event)
          and r.parse(event['utc'])<r.parse(event['primer_inicio'])
          and r.parse(amendment['utc'])<r.parse(event['primer_inicio']), 'Enmienda incompatible')
    check(set(amendment['codigo'])=={'seguimiento.py','informe.py'}
          and (cfg['codigo'] | amendment['codigo'] | {'CRITERIO.md':event['documento']})==fingerprint(),
          'Receta o control modificados')
    check(set(event['lotes_c1']) <= {p.stem for p in (home/'lotes').glob('*.json')}
          and event['lotes_x5']==sorted(p.stem for p in x5.BOOK.glob('*.json')),
          'Falta un lote o se reanudó X5.1')


def audit(home):
    rows = {}
    slots = set()
    for path in sorted((home/'lotes').glob('*.json')):
        batch = read(path)
        check(path.stem == x5.proof(batch), 'Huella de lote distinta')
        for row in batch:
            slot = tuple(row['partido'])
            check(row['id'] not in rows and slot not in slots and row['version']==VERSION
                  and r.parse(row['v2_utc']) <= r.parse(row['emitido']) < r.parse(row['inicio']),
                  'Sello duplicado o inválido')
            rows[row['id']] = row
            slots.add(slot)
    check(len(rows)<=LIMIT, 'Límite de la cohorte excedido')
    return rows


def select(bases, used, schedule, now):
    todo = []
    skipped = Counter()
    for b in sorted(bases.values(), key=lambda x:(x['inicio'],x['id'])):
        game = tuple(b['partido'])
        start = r.parse(b['inicio'])
        if b['id'] in used or not diario.due(now,start):
            continue
        if schedule.get(game)!=b['inicio']:
            skipped['horario distinto'] += 1
            continue
        cal = b.get('V2_cal')
        if not (cal and cal['version']=='V2-T080' and b['V2']['version']=='V2-combinada-paso14'
                and b['V2']['hasta'] < game[1] and
                r.parse(b['emitido']) <= r.parse(cal['emitido']) <= now):
            skipped['sin V2 compatible'] += 1
            continue
        todo.append(b)
    return todo, skipped


def matching(todo):
    # Buscar el panel archivado correspondiente al sello. No estimar posesión a posteriori.
    pending = {tuple(b['partido']):b for b in todo}
    matches = {}
    for folder in (r.lotes() if pending else []):
        if not pending:
            break
        if not (folder/'actualizacion.json').is_file():
            continue
        panel = read(folder/'v2.json')
        extras = {r.ident(x): x for x in panel['extras'].values()}
        check(len(extras)==len(panel['extras']), 'Identidad ambigua en posesión')
        for v in panel['juegos'].values():
            idx = r.ident(v)
            b = pending.get(idx)
            extra = extras.get(idx)
            if not b or not extra or r.ident(extra)!=idx:
                continue
            if (v.get('medias', v['estimacion']) != b['V2']['estimacion']
                    or any(v[k]!=b['V2'][k] for k in ('hasta','probabilidad'))):
                continue
            pos = extra.get('posesion', {})
            if pos.get('real') is not None or pos.get('previsto') is None:
                continue
            mu = np.full((2,len(s.FIELDS)),np.nan)
            mu[:,:10] = b['V2']['estimacion']
            mu[:,10] = pos['previsto']
            if np.isfinite(mu[:,s.CORE]).all() and abs(mu[:,10].sum()-100)<.2:
                matches[b['id']] = (identity(v),mu,x5.proof([v,pos]))
                del pending[idx]
    return matches


def batch_for(todo, matches, data):
    keys, mu, hashes = zip(*(matches[b['id']] for b in todo))
    base = np.stack(mu)
    forecast, details = project(data, keys, base)
    issued = r.iso(r.now())
    result = []
    for i,b in enumerate(todo):
        check(np.isfinite(forecast.means[i][:,s.CORE]).all(), 'Previsión incompleta')
        result.append(dict(version=VERSION,id=b['id'],partido=b['partido'],inicio=b['inicio'],
            emitido=issued,v2_utc=b['V2_cal']['emitido'],v2_base_utc=b['emitido'],
            v2_version=b['V2']['version'],v2_panel=hashes[i],base=clean(base[i]),
            c1=clean(forecast.means[i]),usados=[s.FIELDS[j] for j in np.flatnonzero(forecast.specialist[i])],
            limites=forecast.limited[i].tolist(),dispersion=clean(forecast.dispersion[i]),
            compartido=dict(probabilidad=b['V2_cal']['probabilidad'],top3=b['V2']['marcadores'][:3]),
            corte=details[i]))
    return result


def commit(home, batch, clock=r.now):
    if not batch:
        return
    previous = audit(home)
    ids = {b['id'] for b in batch}
    check(not ids.intersection(previous) and len(batch)==len(ids)
          and len(batch)+len(previous)<=LIMIT, 'Límite o duplicado')
    deadline = min(r.parse(b['inicio']) for b in batch)
    x5.write_once(home/'lotes'/(x5.proof(batch)+'.json'),batch,deadline,clock)


def run(home=HOME, register=False, dry=False):
    with r.lock(home/'ejecucion'):
        guard(protocolo.state(r.records(protocolo.LOG)+protocolo.history()))
        reserve = home/'reserva.json'
        if register and not reserve.exists():
            check(protocolo.state(r.records(protocolo.LOG)).get('X5.1')=='pausado'
                  and protocolo.state(r.records(protocolo.LOG)).get(VERSION)=='retador',
                  'Falta la autorización de plazas en el registro')
            enroll(home)
        if not reserve.exists() and not dry:
            return
        if reserve.exists():
            cfg = read(reserve)
            verify_registration(home,cfg)
            states = protocolo.state(r.records(protocolo.LOG)+protocolo.history())
            check(states.get('X5.1')=='pausado' and states.get(VERSION)=='retador',
                  'Revisar las plazas antes de sellar')
        existing = audit(home)
        now = r.now()
        missing = Counter()
        new = []
        if len(existing)<LIMIT and not (home/'PAUSA').exists():
            folder = r.entrega()
            check(folder is not None, 'Sin entrega')
            bases,_ = x5.paired()
            todo, missing = select(bases, existing, r.calendar(), now)
            season = read(folder/'temporada_2627.json') if todo else None
            if season:
                check(season['season']=='2026/27','Temporada distinta')
                active = {r.gid(g) for g in season['games'] if g.get('real') is None}
                confirmed = [b for b in todo if b['id'] in active]
                if len(confirmed)<len(todo):
                    missing['partido no pendiente'] += len(todo)-len(confirmed)
                todo = confirmed
            matches = matching(todo)
            if len(todo)>len(matches):
                missing['sin panel emparejado'] += len(todo)-len(matches)
            todo = [b for b in todo if b['id'] in matches][:LIMIT-len(existing)]
            if todo:
                frozen = read(home/'historia.json') if reserve.exists() else historical()
                data = history(frozen,season['games']+season['historial'],
                               read(folder/'v2.json')['extras'],now.date().isoformat())
                new = batch_for(todo,matches,data)
                check(r.entrega()==folder,'Cambió la entrega durante el cálculo')
                if not dry:
                    commit(home,new)
                    existing = audit(home)
        cache = read(CACHE) if CACHE.exists() else {}
        text,n = report(list(existing.values()),cache,r.now(),missing,LIMIT)
        if not dry:
            atomic(home/'SEGUIMIENTO.md',text)
        print(VERSION, 'ensayo' if dry else 'registro', 'nuevos',len(new),
              'sellados',len(existing),'finales',n,'incidencias',dict(missing))


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--ensayo',action='store_true')
    group.add_argument('--inscribir',action='store_true')
    args = cli.parse_args()
    run(register=args.inscribir,dry=args.ensayo)
