"""Congelar X5.1 y emitir una vez por partido con V2, R1 y M1 previos.

python -m modelo_europa.v2.paso15.x5.registrar --congelar
python -m modelo_europa.v2.paso15.x5.registrar --emitir
python -m modelo_europa.v2.paso15.x5.registrar --verificar
"""
from collections import Counter
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

import numpy as np

from .. import registro as r, protocolo
from . import previas as model
from .modelo import catalogo
from .previas import require, read

HERE = Path(__file__).resolve().parent
STEP = HERE.parent
PRIVATE = HERE/'privado/previas'
M1 = STEP/'m1/entrega/fase2/privado'
SEAL = PRIVATE/'congelado.json'
BOOK = PRIVATE/'lotes'
VERSION = 'X5.1'


def binary(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,
                      separators=(',',':')).encode('utf8')


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def proof(obj):
    return digest(binary(obj))


def write_once(path,obj,limit=None,clock=r.now):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        f = Path(tmp)/'registro'
        with f.open('xb') as fp:
            fp.write(binary(obj))
            fp.flush()
            os.fsync(fp.fileno())
        if limit is not None:
            require(clock()<limit,'Inicio alcanzado antes de publicar el lote')
        os.link(f,path)


def hashes():
    code = [HERE/k for k in ('modelo.py','catalogo.json','motor.py','mercado.py','previas.py','registrar.py')]
    code += [STEP/k for k in ('capas.py','registro.py','r4/ajuste.py','r4/motor.py',
             'selector_2627/selector.py','factores_2627/modelo_fc.py','factores_2627/datos_fc.py',
             'combinado_2627/combinado.py','mercado_2627/comparar.py','x1/fuentes.py')]
    code += [r.MOD/'actual.py',r.MOD/'copas.py']
    fixed = STEP.parents[2]/read(STEP/'mercado_2627/privado/corte.json')['dir']
    require(fixed.resolve().is_relative_to(STEP.parents[2]),'Archivo fuera de ruta')
    om = r.MOD/'datos/openmatchday_2627'
    data = [model.RATES,model.HU,model.T,model.FC/'selector.npz',model.FC/'parametros.json',
            STEP/'factores_2627/privado/entradas.json',fixed/'temporada_2627.json',
            om/'complemento_ligas.json',om/'contexto.json',STEP/'historicos/alias.json',
            STEP/'mercado_2627/clubes.json',STEP/'mercado_2627/privado/corte.json']
    for folder,pattern in [(om,'*_results.csv'),(om,'*_players.csv'),(STEP/'mercado_2627/privado','*.csv')]:
        data.extend(sorted(folder.glob(pattern)))
    return {p.relative_to(r.MOD).as_posix():digest(p.read_bytes().replace(b'\r\n',b'\n') if p in code
                                                else p.read_bytes()) for p in code+data}


def freeze():
    require(catalogo()['version']==VERSION,'Versión diferente')
    if not SEAL.exists():
        inputs = hashes()
        write_once(SEAL,dict(version=VERSION,corte=model.CUT,huellas=inputs,utc=r.iso(r.now())))
    return verify_seal()


def verify_seal():
    data = read(SEAL)
    require(data['version']==VERSION and data['huellas']==hashes(),'El sello no corresponde al estado local')
    return data


def median(prices,n):
    require(len(prices)>=2 and len({k.strip().casefold() for k in prices})==len(prices),
            'Faltan casas independientes')
    values = np.asarray(list(prices.values()),float)
    require(values.shape==(len(prices),n) and np.isfinite(values).all() and (values>1).all(),
            'Cuota inválida')
    raw = 1/values
    q = np.median(raw/raw.sum(1,keepdims=True),axis=0)
    return q/q.sum()


def price_inputs(row):
    q = np.r_[median(row['precios']['uno'],3),median(row['precios']['total'],2)]
    require(row['M1']['rho']==-.07,'Rho incompatible')
    np.testing.assert_allclose(q,row['M1']['terna_mercado']+row['M1']['total_mercado'],rtol=0,atol=1e-12)
    return 1/q


def quotes():
    latest = {}
    for path in sorted((M1/'lotes').glob('*.json')):
        batch = read(path)
        meta = batch['datos']
        require(meta['lote']==path.stem,'Lote de cuotas ambiguo')
        for name,value in meta['sha256'].items():
            require(name==Path(name).name,'Ruta de fuente incorrecta')
            require(digest((M1/'fuentes'/path.stem/name).read_bytes())==value,'Fuente alterada')
        for row in batch['filas']:
            require(row['lote']==path.stem and row['captura']==meta['capturado']
                    and row['fuente']==meta['fuente'],'Metadatos incompatibles')
            if not row.get('M1'):
                continue
            key = tuple(row['partido'])
            if key not in latest or r.parse(latest[key]['captura'])<r.parse(row['captura']):
                latest[key] = row
    return latest


def paired():
    bases = r.wide(r.records())
    rivals = r.records(STEP/'privado/r1_1/previas.jsonl')
    for folder in r.lotes():
        rivals.extend(r.records(folder/'r1.jsonl'))
    lookup = {g['id']:g for g in rivals}
    require(len(lookup)==len(rivals),'R1 repetida')
    return bases,lookup


def valid(base,other,prices,schedule,now):
    if not other or not prices:
        return False
    key = tuple(base['partido'])
    start = r.parse(base['inicio'])
    if now>=start or not base.get('V2_cal'):
        return False
    if any(tuple(item['partido'])!=key or r.parse(item['inicio'])!=start for item in (other,prices)):
        return False
    if other['id']!=base['id'] or schedule.get(key)!=base['inicio']:
        return False
    if other['emitido_v2']!=base['V2_cal']['emitido']:
        return False
    if prices.get('cal_observada')!=base['V2_cal']['emitido'] or prices.get('base_observada')!=base['emitido']:
        return False
    capture = r.parse(prices['captura'])
    if prices.get('actualizacion') and r.parse(prices['actualizacion'])>capture:
        return False
    return capture<=r.parse(prices['emitido'])<=now and all(
        r.parse(x)<=now for x in [base['emitido'],base['V2_cal']['emitido'],other['emitido']])


def pending():
    states = protocolo.state(r.records(protocolo.LOG)+protocolo.history())
    require(not any(s=='retador' for s in states.values()),'Límite de tres retadores incluyendo R1 y M1')
    bases,rivals = paired()
    schedule = r.calendar()
    offers = quotes()
    current = r.entrega()
    require(current and read(current/'actualizacion.json')['resultadosHasta']==model.CUT,
            'La entrega no coincide con el corte')
    p = read(current/'v2.json')
    require(p['metodo']['version']=='v2_combinada','Versión V2 incompatible')
    extras = {r.ident(g):g for g in p['extras'].values()}
    games = read(current/'temporada_2627.json')
    require(games['season']=='2026/27','Temporada incorrecta')
    available = {r.ident(g) for g in games['games'] if g.get('real') is None}
    eligible = {}
    for k,b in bases.items():
        identity = tuple(b['partido'])
        quote = offers.get(identity)
        if identity in available and valid(b,rivals.get(k),quote,schedule,r.now()):
            ex = extras[identity]
            require(all(ex.get(t,{}).get('real') is None for t in ('posesion','bandas')),'Extra posterior')
            eligible[k] = (b,rivals[k],quote,ex)
    return eligible,len(bases)


def issue(entry,seal,state):
    b,other,quote,ex = entry
    pred = model.forecast(state,b,ex,price_inputs(quote))
    require(pred['origen']['marcadores']=='M1' and pred['origen']['signo']=='R4','Falta especialista principal')
    pairs = [(t['local'],t['visita']) for t in pred['marcadores'][:3]]
    require(pairs==[(t['local'],t['visita']) for t in quote['M1']['marcadores'][:3]],'Discrepancia M1')
    now = r.now()
    require(r.parse(seal['utc'])<=now<r.parse(b['inicio']),'Reloj no admisible')
    return dict(id=b['id'],partido=b['partido'],inicio=b['inicio'],version=VERSION,sello=proof(seal),
                emitido=r.iso(now),emitido_v2=b['V2_cal']['emitido'],emitido_r1=other['emitido'],
                v2_sha256=proof([b['V2'],b['V2_cal']]),r1_sha256=proof(other),extra_sha256=proof(ex),
                desfase_v2_s=(now-r.parse(b['V2_cal']['emitido'])).total_seconds(),
                captura=r.iso(r.parse(quote['captura'])),emitido_m1=quote['emitido'],cuotas_sha256=proof(quote),
                fuente=quote['fuente'],lote=quote['lote'],actualizacion=quote.get('actualizacion'),
                precios={k:quote['precios'][k] for k in ('uno','total')},prediccion=pred)


def audit(seal):
    bases,rivals = paired()
    offers = {proof(q):q for f in (M1/'lotes').glob('*.json') for q in read(f)['filas']}
    seen = set()
    groups = Counter()
    origins = Counter()
    for file in sorted(BOOK.glob('*.json')):
        batch = read(file)
        require(file.stem==proof(batch),'Lote X5 alterado')
        for row in batch:
            key = row['id']
            b,other,q = bases[key],rivals[key],offers[row['cuotas_sha256']]
            require(key not in seen and row['version']==VERSION and row['sello']==proof(seal),'Duplicado o versión distinta')
            require(row['partido']==b['partido']==other['partido']==q['partido']
                    and row['inicio']==b['inicio']==other['inicio']==q['inicio'],'Identidad o inicio incompatible')
            require(row['v2_sha256']==proof([b['V2'],b['V2_cal']]) and row['r1_sha256']==proof(other),
                    'Cambió una referencia')
            stamp = r.parse(row['emitido'])
            require(r.parse(seal['utc'])<=stamp<r.parse(row['inicio']) and r.parse(row['captura'])==r.parse(q['captura'])
                    and valid(b,other,q,{tuple(b['partido']):b['inicio']},stamp),'Registro fuera de tiempo')
            require(all(q['precios'][k]==v for k,v in row['precios'].items()),'Cuotas distintas')
            seen.add(key)
            groups[row['partido'][1]]+=1
            origins.update(row['prediccion']['origen']['cantidades'].values())
    print('Verificados',len(seen),dict(groups),dict(origins))
    return seen


def emit():
    with r.lock(PRIVATE/'emision.jsonl'):
        seal = verify_seal()
        seen = audit(seal)
        queue,total = pending()
        targets = {k:g for k,g in queue.items() if k not in seen}
        print('Bases',total,'elegibles',len(queue),'nuevos',len(targets))
        if targets:
            state = model.prepare()
            block = [issue(item,seal,state) for item in targets.values()]
            require(verify_seal()==seal,'Sello alterado durante la emisión')
            again,_ = pending()
            require(all(key in again and proof(again[key])==proof(value) for key,value in targets.items()),
                    'Han cambiado la agenda o las entradas')
            write_once(BOOK/(proof(block)+'.json'),block,min(r.parse(x['inicio']) for x in block))
        audit(seal)


def main():
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group(required=True)
    for option in ('congelar','emitir','verificar'):
        options.add_argument('--'+option,action='store_true')
    args = parser.parse_args()
    if args.congelar:
        print('Sello',proof(freeze()))
    elif args.emitir:
        emit()
    else:
        audit(verify_seal())


if __name__=='__main__':
    main()
