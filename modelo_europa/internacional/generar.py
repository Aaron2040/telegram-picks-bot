"""Reconstruye el panel privado con los ficheros locales, sin tocar los pronósticos publicados."""
from datetime import date,timedelta
from itertools import permutations
import json,re
import numpy as np
from descargar import BASE,CACHE,CODES
from motor import fit,rates,simulate,train_friendlies
from territorios import catalogo

OUT=BASE/'salida'
NAMES=['Premier League','LaLiga','Serie A','Bundesliga','Ligue 1','Eredivisie','Primeira Liga','Bélgica','Süper Lig','Superliga']
def read(p):return json.loads(p.read_text(encoding='utf8'))
def dump(name,value):
    out=OUT/(name+'.json')
    tmp=out.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf8')
    tmp.replace(out)
def validate(table,played):
    assert len(table)==len({t['id'] for t in table})
    assert sorted(t['pos'] for t in table)==list(range(1,len(table)+1))
    assert len(played)*2==sum(t['pj'] for t in table)
    for t in table:
        results=[(g['goles'][s],g['goles'][1-s]) for g in played for s in (0,1) if g['ids'][s]==t['id']]
        obs=[len(results),sum(h>a for h,a in results),sum(h==a for h,a in results),sum(h<a for h,a in results),
             sum(h for h,a in results),sum(a for h,a in results)]
        if obs!=[t[k] for k in 'pj g e p gf gc'.split()]:raise ValueError((t,obs))
        diff=t['pts']-t['g']*3-t['e']
        if diff:t['ajuste']=diff
def export_rows(tipo,rows):
    import csv
    tmp=OUT/('entrenamiento_'+tipo+'.tmp')
    with tmp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow('fecha competencia id_local id_visitante goles_local goles_visitante'.split())
        for game in sorted(rows,key=lambda g:(g['fecha'],g['liga'],g['ids'])):
            w.writerow([game['fecha'],game['liga'],*game['ids'],*game['goles']])
    tmp.replace(tmp.with_suffix('.csv'))

def main():
    OUT.mkdir(exist_ok=True)
    season=read(BASE.parent/'salida/temporada_2627.json')
    league_games=season['historial']+season['games']
    stop=season['updated'][:10]
    cut=(date.fromisoformat(stop)+timedelta(days=1)).isoformat()
    ids=dict(re.findall(r'"([^"]+)": \[(\d+),',(BASE.parents[1]/'webapp/lab/clubes.js').read_text(encoding='utf8')))
    domestic=[dict(ids=[ids[g['local']],ids[g['visita']]],goles=[s[0] for s in g['real']],fecha=g['fecha'],liga=g['liga'])
              for g in league_games if g.get('real') and g['fecha']<cut]
    source=BASE.parent/'v2/paso11/resultados/torneos.json'
    cups=read(CACHE/'uefa.json' if (CACHE/'uefa.json').is_file() else source)['copas']
    played=[g for t in cups.values() for g in t['partidos'] if g['goles'] is not None]
    assert all(g['fecha']<cut for g in played)
    club=fit(domestic+played,cut)
    dump('modelo_clubes',club)
    # Archivos separados para que dos IDs de proveedores iguales no mezclen club y selección.
    export_rows('clubes',domestic+played)
    domestic_panel={}
    for i,(code,liga) in enumerate(zip(CODES,NAMES)):
        src=read(CACHE/(code+'.json'))
        table=sorted(src['datos'],key=lambda r:r['pos'])
        finished=[g for g in domestic if g['liga']==liga]
        validate(table,finished)
        teams=[r['id'] for r in table]
        visited={tuple(g['ids']) for g in finished}
        future=[(a,b,rates(club,liga,[a,b])) for a,b in permutations(teams,2) if (a,b) not in visited]
        total=(len(table)-1)*2
        split=None
        if code=='den':
            total=32
            split=np.array([[rates(club,liga,[a,b]) for b in teams] for a in teams])
        projection=simulate(table,future,total,817+i,split)
        domestic_panel[liga]=dict(tabla=table,prevista=projection,corte=max(g['fecha'] for g in finished),jornadas=total)
    groups={}
    previous=read(OUT/'panel.json')['copas'] if (OUT/'panel.json').is_file() else {}
    for i,(key,cup) in enumerate(cups.items()):
        table=cup['tabla']
        games=sorted(cup['partidos'],key=lambda g:g['utc'])
        validate(table,[g for g in games if g['goles'] is not None])
        # Cuando llega el marcador de enero, retener la última previa que sí estuvo disponible.
        old={g['id']:g for g in previous.get(key,{}).get('partidos',[])}
        for g in games:
            past=old.get(g['id'])
            if (g['goles'] is not None and past and past['ids']==g['ids'] and
                past['previa'].get('modelo')=='clubes' and past['previa']['corte']<=g['fecha']):
                g['previa']=past['previa']
        # Actualiza las medias de gol futuras al entrar resultados de la fecha 7.
        if any(g['jornada']>6 and g['goles'] is not None for g in games):
            from motor import forecast
            for g in games:
                if g['goles'] is None and g['fecha']>=cut:
                    updated=forecast(rates(club,key,g['ids']))
                    g['previa']=dict(updated,corte=cut,modelo='clubes')
        future=[(*g['ids'],[s[0] for s in g['previa']['estimacion']]) for g in games if g['goles'] is None]
        total=6 if key=='conference' else 8
        final=simulate(table,future,total,913+i)
        groups[key]=dict(tabla=table,prevista=final,jornadas=total,partidos=games,
                         corte=max(g['fecha'] for g in games if g['goles'] is not None))
    catalog={g['id']:g for p in sorted(CACHE.glob('20*.json')) for g in read(p)['datos']
             if g['goles'] is None or g['fecha']<cut}
    games,model=train_friendlies(sorted(catalog.values(),key=lambda g:g['utc']),'2026-01-01',cut)
    dump('modelo_selecciones',model)
    export_rows('selecciones',[g for g in catalog.values() if g['goles'] is not None and g['fecha']<cut])
    groups['amistosos']=dict(partidos=games,corte=max(g['fecha'] for g in games if g['goles'] is not None))
    countries=catalogo(groups)
    panel=dict(ligas=domestic_panel,copas=groups,paises=countries,actualizado=stop,simulaciones=10000,
               clubes=club['n'],selecciones=model['n'])
    dump('panel',panel)
    print('Clubes, selecciones, países:',club['n'],model['n'],len(countries))
    for key,cup in groups.items():
        gs=cup['partidos']
        print(key,len(gs),sum(g['goles'] is not None for g in gs),cup['corte'])
if __name__=='__main__':main()
