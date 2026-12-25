"""V2 combinada con marcadores originales y 1X2 entrenado con UEFA. Se adjuntan únicamente dentro del panel autenticado."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

FILE=Path(__file__).resolve().parents[1]/'modelo_europa/v2/paso14/resultados/panel.json'

from modelo_europa.v2.paso15 import registro, capas

def stamp(snapshot=None):
    current=(Path(snapshot).parent/'v2.json') if snapshot and Path(snapshot).parent.parent==registro.LOTES else FILE
    try:return (current.stat().st_mtime_ns,registro.CFG.stat().st_mtime_ns,current)
    except OSError:return None

@lru_cache(maxsize=1)
def load(version):
    if not version:return {}
    try:
        source=version[2] if isinstance(version,tuple) and len(version)>2 else FILE
        data=json.loads(source.read_bytes())
        if not isinstance(data.get('juegos'),dict):return {}
        return data
    except (OSError,ValueError,AttributeError):
        return {}

def goal_sample(row,seed,size):
    import numpy as np
    mu=np.asarray(row['estimacion'],dtype=float)
    if row.get('simulacionAlineada'):
        matrix=capas.align(capas.poisson(mu[:,0]),row['probabilidad'])
        return capas.draw(matrix,seed,size)
    return np.random.default_rng(seed).poisson(mu[:,0],size=(size,2))

def matched_rows(rows, lookup):
    """Reconciliar cambios de ID solo con una coincidencia completa y única."""
    from collections import defaultdict
    fields = ('liga', 'jornada', 'fecha', 'local', 'visita')
    def index(items):
        by_fixture = defaultdict(list)
        for key, row in items.items():
            if isinstance(row, dict) and all(row.get(field) is not None for field in fields):
                by_fixture[tuple(row[field] for field in fields)].append(key)
        return by_fixture
    current = index(lookup)
    for fixture, old_keys in index(rows).items():
        keys = current.get(fixture, [])
        if len(keys) != 1 or len(old_keys) != 1:
            continue
        key = keys[0]
        yield key, lookup[key], rows[old_keys[0]]


def attach(data,lookup,players,version):
    options=registro.flags()
    bundle=load(version)
    if not bundle or bundle.get('temporada')!=data.get('season'):return
    if bundle.get('metodo',{}).get('version')!='v2_combinada':
        options=dict.fromkeys(options,False)
    count=0
    for key,item,extra in matched_rows(bundle.get('extras',{}),lookup):
        for field in ('posesion','bandas'):
            values=extra.get(field)
            if not values:continue
            # No introducir valores finales en un partido que aún no está resuelto en el panel.
            item[field]=dict(values,real=values.get('real') if item.get('real') else None)
    pairs=list(matched_rows(bundle['juegos'],lookup))
    history=[(row,tuple(int(t[0]) for t in g['real'])) for _,g,row in pairs if g.get('real') and row['hasta']<row['fecha']]
    targets=[row for _,_,row in pairs]
    levels=capas.confidence(history,targets) if options['confianza'] else {}
    factors=capas.factors(history,targets) if options['goles'] else {}
    for key,game,row in pairs:
        if game.get('sinPrevia'):continue
        if (row.get('hasta') and row['hasta']>=game['fecha']) or row['corte']>game['fecha']:continue
        seed=int.from_bytes(hashlib.blake2s(key.encode(),digest_size=5).digest(),'big')
        ident='v'+str(seed)
        if ident in lookup:raise ValueError('Identificador duplicado de V2')
        # Los enlaces de marcador y el reproductor comparten la misma secuencia.
        import numpy as np
        original=row
        row=dict(original,probabilidad=capas.signs(original,options),simulacionAlineada=options['simulacion'])
        if options['goles'] or options['top3']:
            factor=factors.get(registro.ident(row),1.)
            matrix=capas.grid(original,options,factor,'top3')
            mu=np.asarray(row['estimacion'],float).copy()
            mu[:,0]*=factor
            row['estimacion']=mu.tolist()
            row['marcadores']=[dict(local=a,visita=b,probabilidad=float(matrix[a,b])) for a,b in capas.leading(matrix)]
        sample=goal_sample(row,seed,512)
        scores=[]
        for score in row['marcadores']:
            actual=[score['local'],score['visita']]
            ids=np.where((sample==actual).all(axis=1))[0]
            if not len(ids):
                sample=goal_sample(row,seed,data['size'])
                ids=np.where((sample==actual).all(axis=1))[0]
            scores.append(dict(score,escenario=int(ids[0])+1 if len(ids) else None))
        v=dict(key=ident,perfilV2=True,combinada=bundle.get('metodo',{}).get('version')=='v2_combinada',
               estimacion=row['estimacion'],probabilidad=row['probabilidad'],
               hasta=row['hasta'],marcadores=scores,alternativas=[],equiposV2=row['equipos'],
               generado_con=row['generado_con'],size=data['size'])
        v['probabilidadOriginal']=original['probabilidad']
        v['simulacionAlineada']=options['simulacion']
        v['calibrada']=options['calibrar']
        if levels:v['confianza']=levels[registro.ident(row)]
        game['v2']=lookup[ident]=v
        players[ident]=players[key]
        players['cards:'+ident]=players['cards:'+key]
        count+=1
    if count:
        data['v2Info']=dict(metodo=bundle.get('metodo',{}),fecha=bundle['hasta'],partidos=count,comparacion=bundle['comparacion'],extraStats=bundle.get('extraStats',{}))

def simulate(row,seed,size):
    import numpy as np
    mu=np.asarray(row['estimacion'],dtype=float)
    rng=np.random.default_rng([seed,6])
    v=np.zeros((size,2,10),dtype=np.int32)
    v[:,:,0]=goal_sample(row,seed,size)
    v[:,:,2]=v[:,:,0]+rng.poisson(np.maximum(0,mu[:,2]-mu[:,0]),size=(size,2))
    extras=rng.poisson(np.maximum(0,mu[:,1]-mu[:,2]),size=(size,2))
    v[:,:,1]=v[:,:,2]+extras
    v[:,:,8]=rng.binomial(extras,np.clip(mu[:,8]/np.maximum(.0001,mu[:,1]-mu[:,2]),0,1))
    v[:,:,9]=v[:,::-1,2]-v[:,::-1,0]
    v[:,:,3:8]=rng.poisson(mu[:,3:8],size=(size,2,5))
    return v
