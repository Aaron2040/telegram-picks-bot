"""Private season projections. Only the model snapshot for the ongoing season is served."""
import json, re, os, sys, time, threading, subprocess
from datetime import datetime,timezone
from functools import lru_cache
from pathlib import Path
from modelo_europa import principales
from tools import lab_v2, lab_finales
from modelo_europa.v2.paso15 import registro, cuotas

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "webapp" / "lab"
DATA = ROOT / "modelo_europa" / "salida"
ASSETS = {"/modelo": "index.html", "/modelo/": "index.html",
          "/modelo/app.js": "app.js", "/modelo/app.css": "app.css"}
for name in ("clubes.js", "torneos.js", "globe.js", "flags.js", "atlas.png"):
    ASSETS["/modelo/"+name] = name
ASSETS.update({"/modelo/crests/"+p.name: "crests/"+p.name
               for p in (UI/"crests").glob("*.png") if re.fullmatch(r"[0-9]+(?:-dark)?",p.stem)})
# Explicit, versioned allowlist: image URLs are cached for a day.
for name in ("ENG-26.svg", "ESP.png", "ITA-26.png", "GER-26.svg", "FRA.webp",
             "NED-26.svg", "POR-26.png", "BEL-26.png", "TUR-26.png", "DEN.webp",
             "UCL-26.png", "UEL-26.png", "UECL-26.svg", "FRI-26.png"):
    ASSETS["/modelo/leagues/"+name] = "leagues/"+name
N_SIM = 100000
_lock=threading.Lock()
_last=0
auto_update=False

def snapshot():
    today=datetime.now(timezone.utc).date()
    year=today.year-int(today.month<7)
    if year==2026:
        cycle=registro.entrega()
        if cycle:return cycle/'temporada_2627.json'
    return DATA / f'temporada_{year%100:02}{(year+1)%100:02}.json'

def refresh_if_due(path):
    global _last
    now=time.time()
    if not auto_update or path.name=='temporada_2627.json':return
    if path.exists():
        stat=path.stat()
        loaded=archive(path,(stat.st_mtime_ns,lab_v2.stamp()))[0].get('ultimaCarga',stat.st_mtime)
        if now-loaded<21600:return
    if now-_last<1800:
        return
    def refresh():
        try:
            with (DATA/'actualizacion.log').open('a',encoding='utf8') as log:
                subprocess.run([sys.executable,str(DATA.parent/'actual.py')],cwd=ROOT,
                    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','PYTHONUTF8':'1'},
                    stdout=log,stderr=log,timeout=1800,check=True,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                # El registro de previas usa solo los archivos terminados. No vuelve a entrenar.
                if path.name == "temporada_2627.json":
                    flags=registro.flags()
                    if flags['registro'] or flags['cuotas']:
                        subprocess.run([sys.executable,"-m","modelo_europa.v2.paso15.jornada"],cwd=ROOT,
                                       env={**os.environ,"OPENBLAS_NUM_THREADS":"1"},
                                       stdout=log,stderr=log,timeout=240,check=True,
                                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                        archive.cache_clear()
                # El generador valida cada tabla y publica el nuevo archivo completo de forma atómica.
                subprocess.run([sys.executable,str(DATA.parent/'internacional'/'actualizar.py')],cwd=ROOT,
                    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','PYTHONUTF8':'1'},
                    stdout=log,stderr=log,timeout=360,check=True,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        finally:
            _lock.release()
    if now-_last>=1800 and _lock.acquire(False):
        _last=now
        threading.Thread(target=refresh,daemon=True).start()

@lru_cache(maxsize=1)
def archive(path,stamp):
    data=json.loads(path.read_text(encoding='utf8'))
    espn = lab_finales.restore(data) if isinstance(stamp,tuple) and len(stamp)>2 and stamp[2] else None
    players={g['key']:g.pop('players') for g in data['games']}
    for g in data['games']:
        players['cards:'+g['key']]=g.pop('fichas',[])
    if data['size'] not in (10000,N_SIM):raise OSError('Número de escenarios inesperado')
    lookup={g['key']:g for g in data['games']}
    for g in data['games']:
        for variant in ('base','estilo','duelo','copas','hibrido','movil'):
            if not g.get(variant):continue
            key=g[variant]['key']
            lookup[key]=g[variant]
            players[key]=players[g['key']]
            players['cards:'+key]=players['cards:'+g['key']]
    # Enviar primero solo las fichas del selector. Cargar el detalle bajo demanda.
    index=[]
    for g in data.pop('historial',[]):
        key=g['key']
        if key in lookup:raise ValueError('Partido repetido en el historial')
        players[key]=g.pop('players',[])
        players['cards:'+key]=g.pop('fichas',[])
        lookup[key]=g
        for variant in ('duelo','copas','hibrido','movil'):
            if not g.get(variant):continue
            dk=g[variant]['key']
            if dk in lookup:raise ValueError('Clave duplicada')
            lookup[dk]=g[variant]
            players[dk]=players[key]
            players['cards:'+dk]=players['cards:'+key]
        index.append({k:g[k] for k in ('liga','fecha','local','visita','jornada','key')} |
                     {'real':[[side[0]] for side in g['real']],'historico':True,'sinPrevia':g.get('sinPrevia',False)})
    for h in list(lookup.values()):
        if 'ensayo' not in h:continue
        key=h['key']
        trial=h['ensayo']
        if trial['key'] in lookup:raise ValueError('Clave de ensayo repetida')
        lookup[trial['key']]=trial
        players[trial['key']]=players[key]
        players['cards:'+trial['key']]=players['cards:'+key]
    lab_v2.attach(data,lookup,players,stamp[1] if isinstance(stamp,tuple) else lab_v2.stamp())
    principales.prepare(dict(data, historial=[lookup[g['key']] for g in index]))
    if registro.flags()['cuotas']:
        frozen=registro.wide(registro.records())
        for item in lookup.values():
            if 'jornada' in item and 'liga' in item and 'local' in item and registro.gid(item) in frozen:
                item['priceKey']=item['key']
    if espn is not None:
        lab_finales.attach(data, players, espn)
        data['count']=len(index)+sum(g.get('real') is not None for g in data['games'])
    lab_finales.attach_sealed(data['games']+[lookup[g['key']] for g in index])
    data['calendario']=index
    return data,lookup,players

@lru_cache(maxsize=6)
def scenarios(path,stamp,key):
    from modelo_europa.entrenar import simulate, simulate_style
    import numpy as np
    data,games,_=archive(path,stamp)
    if key.startswith('v'):
        return lab_v2.simulate(games[key],int(key[1:]),data['size'])
    if key.startswith('s'):
        return simulate_style(games[key]['mezcla'],int(key[1:]),data['size'])
    return simulate(np.array(games[key]['estimacion']),int(key[1:]),10000 if key.startswith('b') else data['size'])

@lru_cache(maxsize=6)
def hybrid(path,stamp,key):
    from modelo_europa.previa_sim import summarize
    p=archive(path,stamp)[1][key]
    return p if 'cantidades' in p and p.get('desglose') and 'line' in p['desglose'][0] else dict(p,**summarize(p))

def watch_lineups():
    # Solo los partidos programados en el panel. La actualización completa usa el mismo bloqueo.
    while auto_update:
        try:
            path=snapshot()
            data=archive(path,panel_stamp(path))[0]
            now=time.time()
            starts=[g.get('hibrido',{}).get('previaXI',{}).get('inicio') for g in data['games'] if not g['real']]
            due=any(t and 0<datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()-now<=7200 for t in starts)
            if due and _lock.acquire(False):
                try:
                    with (DATA/'actualizacion.log').open('a',encoding='utf8') as log:
                        if path.name=='temporada_2627.json' and registro.flags()['registro']:
                            subprocess.run([sys.executable,'-m','modelo_europa.v2.paso15.variables','--onces'],cwd=ROOT,
                                stdout=log,stderr=log,timeout=170,check=False,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                        if path.name!='temporada_2627.json' or not registro.entrega():
                            subprocess.run([sys.executable,str(DATA.parent/'hibrido.py'),'--onces'],cwd=ROOT,
                                env={**os.environ,'OPENBLAS_NUM_THREADS':'1','PYTHONUTF8':'1'},
                                stdout=log,stderr=log,timeout=200,check=True,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                finally:
                    _lock.release()
        except (KeyError,OSError,ValueError,subprocess.SubprocessError) as exc:
            print('No se pudo actualizar el once',type(exc).__name__,flush=True)
        time.sleep(240)

def catalog_zones(country,books):
    from tools.mini_directory import AREAS
    zones=set(AREAS['divisions'].get(country,{}).values())
    for brand in books:
        for entry in brand['sites']:
            zones.update(entry['zones'])
            if country=='CH' and entry.get('label'):zones.add(entry['label'])
    return sorted(zones)

def directory(country,books,index):
    zones=catalog_zones(country,books)
    if index<0 or index>len(zones):raise ValueError('Región desconocida')
    zone=zones[index-1] if index else None
    result=[]
    for brand in books:
        entries=[]
        for site in brand['sites']:
            areas=site['zones'] or ([site['label']] if country=='CH' and site.get('label') else [])
            if zone and areas and zone not in areas:continue
            if not site['url'].startswith('https://'):continue
            entries.append(dict(url=site['url'],zones=areas,label='' if country=='CH' else site.get('label',''),
                                checked=bool(site.get('checked'))))
        if entries:result.append(dict(name=brand['name'],icon=brand.get('icon',''),sites=entries))
    return {'books':result,'zone':zone}

def archived_evaluation(panel):
    """Informe histórico opcional, separado de los finales nuevos de ESPN."""
    if panel.get('season') != '2026/27':
        return None
    try:
        report = json.loads((DATA/'evaluacion_temporal.json').read_bytes())
        cutoff = datetime.fromisoformat(report['corte']).date()
        end = datetime.fromisoformat(report['actualizado']).date()
        published = datetime.fromisoformat(panel['updated']).date()
        if not (datetime(2026, 7, 1).date() <= cutoff <= end <= published
                and end < datetime(2027, 7, 1).date()):
            return None
        if not isinstance(report['cobertura'], list):
            return None
        for group in ('fijos', 'periodo', 'ultimos'):
            if not {'n','original','base100k','nuevo','stats','jugadores'} <= report[group].keys():
                return None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    report.pop('porLiga', None)
    return report


def panel_stamp(path):
    return path.stat().st_mtime_ns,lab_v2.stamp(path),lab_finales.stamp(path)


def payload(path, user, admin_id, *, catalog=None, country=None, quote=None):
    if not admin_id or user.get("id") != admin_id or user.get("is_bot"):
        raise ValueError("Acceso restringido")
    if path == "/modelo/suerte":
        from modelo_europa.v2.paso15 import suerte
        return suerte.view()
    if path == "/modelo/competiciones":
        cycle=registro.entrega()
        source=cycle/'internacional.json' if cycle else DATA.parent/"internacional"/"salida"/"panel.json"
        return json.loads(source.read_text(encoding="utf8"))
    file=snapshot()
    if path == "/modelo/datos":
        refresh_if_due(file)
    stamp=panel_stamp(file)
    revision=f'{stamp[0]}-{stamp[2]}'
    if path == '/modelo/finales':
        return {'revisionFinales':revision}
    data,games,players=archive(file,stamp)
    match=re.fullmatch(r"/modelo/cuotas/([gsr][0-9]{1,13})",path)
    if match:
        g=games.get(match[1])
        if not g or not g.get('priceKey'):raise ValueError("Partido no registrado")
        return cuotas.serve(g,(p for p in games.values() if p.get('priceKey')),quote)
    if path == "/modelo/datos":
        data=dict(data, revisionFinales=revision)
        if 'evaluacion' not in data:
            report=archived_evaluation(data)
            if report is not None:
                data['evaluacion']=report
        if catalog is None:return data
        regions={c:catalog_zones(c,entries) for c,entries in catalog.items() if len(c)==2}
        return dict(data,directory=dict(country=country if country in regions else None,regions=regions))
    check=re.fullmatch(r"/modelo/once/(g[0-9]{1,13})",path)
    if check:
        g=games.get(check.group(1))
        if not g or g.get('real'):return {'hibrido':None}
        return {'hibrido':g.get('hibrido'),'movil':g.get('movil')}
    places=re.fullmatch(r"/modelo/casas/([A-Z]{2})/([0-9]{1,3})",path)
    if places and catalog:
        code,zone=places.groups()
        if code not in catalog:raise ValueError('País desconocido')
        return directory(code,catalog[code],int(zone))
    detail=re.fullmatch(r"/modelo/partido/([sr][0-9]{1,13})",path)
    if detail:
        key=detail.group(1)
        g=games.get(key)
        if not g or not g.get('historico'):raise ValueError('Actualiza el calendario')
        if g.get('sinPrevia'):return g
        import numpy as np
        sums=scenarios(file,stamp,key).sum(axis=1)
        interval=np.quantile(sums,[.1,.9],axis=0,method='inverted_cdf').astype(int).tolist()
        response=dict(g,intervalo=interval)
        for version in ('hibrido','movil'):
            if version not in g:continue
            h=g[version]
            main=hybrid(file,stamp,h['key'])
            trial=hybrid(file,stamp,h['ensayo']['key'])
            response[version]=dict(main,ensayo=trial)
        return response
    m = re.fullmatch(r"/modelo/(escena|jugadores)/([bgsrdchejxv][0-9]{1,13})(?:/([0-9]{1,6}))?",path)
    if not m:
        raise ValueError("Ruta desconocida")
    mode, key, num = m.groups()
    if key not in games:raise ValueError("Actualiza la jornada")
    if key[0] in ('h','e','j','x'):
        if mode=='jugadores' and num is None:
            p=hybrid(file,stamp,key)
            return dict(players=players[key],cards=players.get('cards:'+key,[]),
                        indicators=p['cantidades'],totals=p['desglose'],
                        markets=principales.markets(p,p['desglose']))
        if mode=='escena' and num:
            from modelo_europa.previa_sim import play
            return {'counts':play(games[key],int(num))}
        raise ValueError('Solicitud inválida')
    if mode == "jugadores" and num is None:
        from modelo_europa.indicadores import rank_events,breakdown
        sim=None if games[key].get('sinPrevia') else scenarios(file,stamp,key)
        totals=[] if sim is None else breakdown(sim)
        return {"players":players[key],"cards":players.get("cards:"+key,[]),
                "indicators":[] if sim is None else rank_events(sim),"totals":totals,
                "markets":[] if sim is None else principales.markets(games[key],totals,sim=sim)}
    if games[key].get('sinPrevia'):raise ValueError("Sin simulación previa")
    if mode != "escena" or num is None or not 1 <= int(num) <= (10000 if key.startswith("b") else data["size"]):
        raise ValueError("Escenario fuera de rango")
    response={"counts":scenarios(file,stamp,key)[int(num)-1].tolist()}
    if key.startswith('s'):
        from modelo_europa.entrenar import lineup_labels
        mix=games[key]['mezcla']
        choice=lineup_labels(mix,int(key[1:]),data['size'])[int(num)-1]
        response['rotation']=mix[choice]['rotados']
    return response
