"""Predicciones reproducibles. La clave depende exclusivamente del encuentro y de sus parámetros."""
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os
import numpy as np
from temporada import FOLDER,identity
import previa_sim as engine
import previa_fuentes as pf
import indicadores as ind

CACHE=FOLDER/'muestras'
def seed(k):
    return str(int.from_bytes(hashlib.sha256(k.encode()).digest()[:5],'big'))

def signature(k,model):
    params=[k,model['medias'],model['goles'],engine.N,engine.BLOCK,ind.LINES,'v1']
    return hashlib.sha256(json.dumps(params).encode()).hexdigest()

def run(item):
    k,b=item
    path=CACHE/(signature(k,b)+'.json')
    if path.exists():return json.loads(path.read_bytes())
    key='h'+seed(k)
    mu=np.asarray(b['medias']).copy()
    mu[:,0]=b['goles']
    mu=engine.reconcile(mu)
    result=engine.goal_sample(key,mu)
    stats=engine.simulate(np.asarray(b['medias']),int(key[1:]),100000)
    entries=ind.breakdown(stats)
    result.update(key=key,estimacion=mu.tolist(),medias=b['medias'],cantidades=ind.rank_events(stats),desglose=entries)
    pf.write(path,result)
    return result

def compute(bases):
    CACHE.mkdir(parents=True,exist_ok=True)
    out={}
    with ThreadPoolExecutor(max_workers=min(4,os.cpu_count() or 2)) as pool:
        for i,(key,item) in enumerate(zip(bases,pool.map(run,bases.items())),1):
            out[key]=item
            if i%200==0:print('Simulados',i,flush=True)
    return out

if __name__=='__main__':
    import temporada as t
    subjects={identity(g) for g in t.panel() if not g['sinPrevia'] and (g['real'] or g['fecha']<=str(t.a.TODAY+t.timedelta(days=17)))}
    bases=json.loads((FOLDER/'bases.json').read_bytes())
    print('Muestras',len(compute({k:b for k,b in bases.items() if k in subjects})),flush=True)
