"""Copia de trabajo desechable para las entradas de la temporada."""
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import registro as r, datos_ciclo as dc
import copas

ROOT = r.MOD.parent
CACHE = r.MOD/'datos/openmatchday_2627'
UEFA = r.MOD/'internacional/salida/panel.json'
SEASON = 'temporada_2627.json'
AUTO = Path(__file__).resolve().parent


def check(value,reason):
    if not value:
        raise ValueError(reason)


def process(script, *args, cwd, timeout=2400):
    env=dict(os.environ,PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable,'-B',str(script),*map(str,args)],cwd=cwd,env=env,check=True,
                   creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=timeout)


def read(p):
    return json.loads(p.read_bytes())


def save(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')


def copy_inputs(work):
    mod=work/'modelo_europa'
    mod.mkdir()
    for p in r.MOD.glob('*.py'):
        shutil.copy2(p,mod/p.name)
    (mod/'salida').mkdir()
    for name in ('calibracion_2627.json','referencia_top3_20261221.json','previas_2627.json',SEASON):
        shutil.copy2(r.MOD/'salida'/name,mod/'salida'/name)
    for name in ('estilo_2627/previas.json','temporada_completa_2627/antes.json'):
        src=r.MOD/'salida'/name
        if src.is_file():
            (mod/'salida'/name).parent.mkdir(exist_ok=True)
            shutil.copy2(src,mod/'salida'/name)
    # La caché de simulaciones usa una firma de entradas, tasas, tamaño y líneas.
    sims=r.MOD/'salida/temporada_completa_2627/muestras'
    if sims.is_dir():shutil.copytree(sims,mod/'salida/temporada_completa_2627/muestras')
    shutil.copytree(CACHE,mod/'datos'/CACHE.name)
    shutil.copytree(r.MOD/'internacional',mod/'internacional',ignore=shutil.ignore_patterns('__pycache__','*.zip'))
    for rel in ('webapp/lab/clubes.js','webapp/lab/flags.js','modelo_europa/v2/paso11/resultados/torneos.json'):
        (work/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/rel,work/rel)
    return mod


def download(work,prices=True):
    mod=copy_inputs(work)
    cache=mod/'datos'/CACHE.name
    def get(pair):
        folder,kind=pair
        if kind in ('fixtures','results') and folder in dc.actual.FOLDERS:
            rows=dc.fetch(pair)
        else:
            url=dc.BASE+folder+'/'+kind+'_2627.csv'
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(url,timeout=25) as response:
                        rows=dc.actual.records(response.read())
                    break
                except OSError:
                    if attempt==2:raise
                    time.sleep(1+attempt)
        needed={'date','home','away'} | ({'starter','player_id','side'} if kind=='players'
            else {'ft_home','ft_away'} if kind=='results' else {'time','gw'})
        check(rows and needed<=rows[0].keys() and all(None not in x for x in rows),'Esquema incorrecto '+folder+' '+kind)
        path=cache/(folder+'_'+kind+'.csv')
        old=dc.actual.records(path.read_bytes()) if path.exists() else []
        check(not (folder in copas.CUPS and len(rows)<len(old)), 'Retroceso en copas '+folder)
        with path.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
        return pair,rows,(old!=rows)
    pairs=[(f,k) for f in dc.actual.FOLDERS for k in ['results','fixtures','players']]
    pairs+=[(c,'results') for c in copas.CUPS]
    with ThreadPoolExecutor(5) as pool:
        obs=list(pool.map(get,pairs))
        responses=list(pool.map(dc.q.source,dc.actual.FOLDERS)) if prices else []
    alerts=[]
    odds=[]
    for folder,(items,status) in zip(dc.actual.FOLDERS,responses):
        if status=='ok':odds.extend(items)
        else:alerts.append('Sin cuotas publicadas para '+dc.actual.FOLDERS[folder]+'.')
    table={key:rows for key,rows,_ in obs}
    changes=['/'.join(k) for k,_,diff in obs if diff]
    source={f:{k:table[f,k] for k in ('fixtures','results')} for f in dc.actual.FOLDERS}
    save(work/'entradas.json',dict(source=source,precios=odds,avisos=alerts,cambios=changes))
    return source,odds,alerts,changes

def selected(source):
    # La misma ventana móvil de actual.prepare, sin interpretar una fecha lejana como nueva previa.
    from datetime import timedelta, date
    selected=set()
    for folder,both in source.items():
        days=sorted({x['date'] for x in both['fixtures'] if x['date']>=str(dc.actual.TODAY)})
        if days:
            last=str(date.fromisoformat(days[0])+timedelta(days=6))
            for row in both['fixtures']:
                if days[0]<=row['date']<=last:
                    selected.add(dc.identity(folder,row)[0])
    return selected


def prepare_season(work,source,changes,previous):
    mod=work/'modelo_europa'
    path=mod/'salida'/SEASON
    prior=read((previous/SEASON) if previous else r.BASE)
    check(prior['season']=='2026/27' and dc.actual.SEASON=='2627','Temporada no autorizada')
    # Reutilizar el lote auxiliar solo si los datos y la ventana son los mismos.
    inputs=[p for p in sorted((mod/'datos'/CACHE.name).glob('*.csv'))]
    import hashlib
    digest=hashlib.sha256()
    for p in inputs:
        digest.update(p.name.encode())
        digest.update(p.read_bytes())
    stamp=digest.hexdigest()
    old=read(previous/'actualizacion.json') if previous else {}
    previous_games={r.ident(g) for g in prior['games'] if g.get('real') is None}
    same=old.get('datos')==stamp and old.get('dia')==str(dc.actual.TODAY)
    if not previous:
        # La hora y el descanso de partidos ya finalizados y los turnos lejanos no cambian J2.
        ignored={'time','ht_home','ht_away','ht_result'}
        def keep(rows):
            return [{k:v for k,v in x.items() if k not in ignored} for x in rows]
        same=all(k.endswith('/fixtures') or (k.endswith('/results') and
                 keep(dc.actual.records((CACHE/(k.replace('/','_')+'.csv')).read_bytes()))==
                 keep(dc.actual.records((mod/'datos'/CACHE.name/(k.replace('/','_')+'.csv')).read_bytes())))
                 for k in changes)
    def window(games):
        return {(league,day,h,a) for league,day,week,h,a in games}
    if same and window(selected(source))==window(previous_games) and previous_games<=selected(source):
        prior.pop('actualizacionV2',None)
        prior['updated']=str(dc.actual.TODAY)
        save(path,prior)
    else:
        process(AUTO/'nacional.py',mod,cwd=work)
    check(read(path)['updated']==str(dc.actual.TODAY),'Fecha de temporada inválida')
    if previous:
        shutil.copy2(previous/'internacional.json',mod/'internacional/salida/panel.json')
    process(mod/'internacional/actualizar.py',cwd=work,timeout=480)
    process(AUTO/'generar.py',work,cwd=ROOT,timeout=900)
    return stamp
