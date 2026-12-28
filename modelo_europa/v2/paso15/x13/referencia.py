"""Solo lectura del panel congelado y sellos V2. Sin invocar tareas."""
from .datos import *
from ..x6.comparar import baseline
from ..x6 import motor as m
from functools import lru_cache
from scipy.special import gammaln

def check_matrix(v):
    mu=np.array(v['estimacion'])[:,0]
    return max(abs(np.exp((y*np.log(mu)-mu-gammaln(y+1)).sum())-z['probabilidad'])
               for z in v['marcadores'][:3] for y in [np.array([z['local'],z['visita']])])

@lru_cache(maxsize=1)
def later():
    folder=BASE/'privado'
    events=r.records(folder/'registro.jsonl')
    for path in sorted((folder/'jornadas').glob('20*/eventos.jsonl')):
        events+=r.records(path)
    book=r.wide(events)
    finals=read(folder/'finales_sellados.json')
    rows=[]
    ref={}
    pending={}
    for i,res in finals.items():
        b=book[i]
        lg,day,w,h,a=b['partido']
        code=m.CODE[lg]
        v=b['V2']
        cal=b['V2_cal']
        ensure(r.parse(b['emitido'])<=r.parse(cal['emitido'])<r.parse(b['inicio'])==r.parse(res['start']),'Hora de sello')
        ensure(v['hasta']<day and day>'2026-12-22' and w>=2,'Corte posterior')
        g=game(2026,code,day,code+'/'+m.norm(h),code+'/'+m.norm(a),vals(np.asarray(res['stats'],float)),week=w)
        ensure(keys(g) not in ref and 'goles' in g['z'],'Identidad de sello')
        rows.append(g)
        mu=np.full((2,12),np.nan)
        x=np.asarray(v['estimacion'],float)
        mu[:,:x.shape[1]]=x
        pending[i]=mu
        top=np.array([[u['local'],u['visita']] for u in v['marcadores'][:3]])
        ref[keys(g)]=(np.asarray(cal['probabilidad']),top,mu,check_matrix(v))
    # Solo se acepta el anexo de posesión si el archivo previo reproduce el sello.
    for path in sorted((folder/'jornadas').glob('20*/actualizacion.json')):
        if not pending:break
        try:
            stamp=r.parse(read(path)['utc'])
            if all(stamp>=r.parse(book[i]['inicio']) for i in pending):continue
            panel=read(path.with_name('v2.json'))
        except (PermissionError,FileNotFoundError):continue
        forecasts={r.gid(v):v for v in panel['juegos'].values()}
        for z in panel['extras'].values():
            i=r.gid(z)
            if i not in pending or i not in forecasts or stamp>=r.parse(book[i]['inicio']):continue
            if any(forecasts[i][k]!=book[i]['V2'][k] for k in ('hasta','estimacion','probabilidad')):continue
            field=z.get('posesion') or {}
            if field.get('previsto') and field.get('real') is None:
                pending.pop(i)[:,10]=field['previsto']
    return rows,ref

def reference(test):
    src=read(MOD/'salida/temporada_2627.json')
    panel=read(MOD/'v2/paso14/resultados/panel.json')
    old={m.identity(g):g for g in src['games']+src['historial'] if g.get('real') and g['jornada']>=2}
    ensure(len(old)==1320 and max(old)[0]<='2026-12-22','Bloque 1320')
    new=later()[1]
    ensure(set(old).isdisjoint(new) and set(old)|set(new)=={keys(g) for g in test},'Bloques distintos')
    out=[]
    for t in test:
        k=keys(t)
        if k in new:out.append(new[k]);continue
        g=old[k]
        ensure(list(t['z']['goles'])==[a[0] for a in g['real']],'Resultado distinto')
        v=panel['juegos'][g['key']]
        out.append((*baseline(k,'V2',g,v,panel['extras'].get(g['key'])),check_matrix(v)))
    return tuple(map(np.array,zip(*out)))
