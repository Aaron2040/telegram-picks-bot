"""Solo inventario. No entrena, no descarga y no escribe en el modelo de producción."""
from collections import Counter, defaultdict
import csv
from datetime import date
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import actual as a
from fuentes_recientes import LEAGUES

PUBLIC=HERE/'fuentes'
CACHE=a.ROOT/'datos/openmatchday_2627'
CODES=dict(zip(LEAGUES, 'en es it de fr nl pt be tr dk'.split()))
TOUR=dict(zip(LEAGUES, 'eng.1 esp.1 ita.1 ger.1 fra.1 ned.1 por.1 bel.1 tur.1 den.1'.split()))
FIELDS='partidos goles xG tiros XI_acta XI_antes bajas_ambos DT arbitro cuotas_1X2'.split()
MISSING='ND'


def read(path):
    return json.loads(path.read_bytes())


def count(n):
    return n if n else MISSING


def pair(seq,integer=False):
    if not isinstance(seq,(list,tuple)) or len(seq)!=2:return False
    try:
        return all(math.isfinite(float(v)) and float(v)>=0 and
                   (not integer or float(v).is_integer()) for v in seq)
    except (ValueError,TypeError):
        return False


def table(path,rows):
    fields=list(rows[0])
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter=';')
        w.writeheader()
        w.writerows(rows)


def base(league,year,source):
    return dict(liga=league,temporada=f'{year}/{(year+1)%100}',fuente=source,
                **dict.fromkeys(FIELDS,MISSING),primer_partido=MISSING,ultimo_partido=MISSING,
                disponibilidad='Publicación histórica ND',licencia=LICENSE[source])


def dates(row,days):
    if days:
        row.update(primer_partido=min(days),ultimo_partido=max(days))
    return row


def open_scores(year,code):
    stem=f'{year}-{(year+1)%100}_{CODES[code]}'
    file=PUBLIC/(stem+'.json')
    rows={}
    if file.exists():
        for g in read(file)['matches']:
            score=g.get('score')
            if isinstance(score,dict):score=score.get('ft')
            if pair(score,True):
                rows[g['date'],g['team1'],g['team2']]=score
    elif (file:=PUBLIC/(stem+'.txt')).exists():
        # La misma gramática de calendarios.py. Solo encuentros con goles al final.
        day=None
        for line in file.read_text('utf-8-sig').splitlines():
            m=re.match(r'^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d+)',line.strip())
            if m:
                month='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(m[1])+1
                day=date(year+int(month<7),month,int(m[2])).isoformat()
            score=re.search(r'^(?:\d\d?:\d\d\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s|$)',line.strip())
            if score and day:
                rows[day,score[1].strip(),score[2].strip()]=[score[3],score[4]]
    return [key[0] for key in rows]


def espn(year,code):
    by_id={}
    for path in (CACHE/'previa').glob(TOUR[code]+'_??????.json'):
        for mid,kick,teams,score,names in read(path)['rows']:
            if f'{year}-07-01'<=kick<f'{year+1}-07-01' and pair(score,True):
                by_id[mid]=kick[:10]
    return list(by_id.values())


def xg_history():
    results=defaultdict(dict)
    competitions={v:k for k,v in LEAGUES.items()}
    with (PUBLIC/'xgmind.csv').open(encoding='utf-8-sig') as fp:
        for r in csv.DictReader(fp):
            code=competitions.get((r['country'],r['league']))
            if not code or r['season_year'] not in ('2023','2024','2025','2026'):continue
            year=int(r['season_year'])
            if not f'{year}-07-01'<=r['match_date']<f'{year+1}-07-01':continue
            if r['match_date']>'2026-12-22':continue
            key=(r['match_date'],r['home_team'],r['away_team'])
            row=results[code,year]
            if key in row:
                assert row[key]==r, 'Partido ambiguo en XG Mind'
            row[key]=r
    return results


def latest(folder,league,ctx,ext,detail):
    code=folder[:3]
    results={}
    for r in a.read(folder,'results'):
        k=a.identity(folder,r)
        if not '2026-07-01'<=k[0]<='2026-12-22':continue
        if k in results:
            assert all(results[k][s]==r[s] for s in ['ft_home','ft_away'])
        if k not in results or sum(bool(v) for v in r.values())>=sum(bool(v) for v in results[k].values()):
            results[k]=r
    # Misma clave y criterio de disponibilidad de partidos que el panel.
    players=defaultdict(set)
    for player in a.read(folder,'players'):
        if player.get('starter')=='1' and player.get('player_id'):
            players[a.identity(folder,player),player['side']].add(player['player_id'])
    reports=ctx['reports'] if code=='ENG' else ext['reports'].get(code,{})
    extra=ctx['matches'].get(folder,{})
    supplement=ext['xg'].get(code,{})
    cnt=Counter()
    for k,r in sorted(results.items()):
        day=k[0]
        def full(cols):
            return pair([r.get(col) for col in cols],True)
        goals=full(('ft_home','ft_away'))
        shots=full(('home_shots','away_shots'))
        xi=all(len(players[k,side])==11 for side in 'HA') and not players[k,'H']&players[k,'A']
        stamps=[]
        for name in k[1:]:
            stamps.append(max((d for d,v in reports.items() if 0<(date.fromisoformat(day)-date.fromisoformat(d)).days<=10
                            and v.get('clubs',{}).get(name) is not None),default=None))
        xg_dates={}
        key='|'.join(k)
        if pair([r.get('home_xg'),r.get('away_xg')]):xg_dates['Open Matchday/ESPN']=MISSING
        match=extra.get(key,{})
        if pair(match.get('xg')):
            src=match['source']
            xg_dates[src]='2026-11-10' if src=='11footy' and day<='2026-11-10' else MISSING
        xm=supplement.get(key)
        if (goals and xm and pair(xm['xg']) and xm['goals']==[int(r['ft_home']),int(r['ft_away'])]
                and day<xm['day']<='2026-12-22'):
            xg_dates['XG Mind']=xm['day']
        cnt.update(dict(partidos=1,goles=int(goals),tiros=int(shots),XI_acta=int(xi),
                        bajas_ambos=int(all(stamps)),xG=int(bool(xg_dates))))
        detail.append(dict(liga=league,fecha_partido=day,local=k[1],visitante=k[2],
                           fuente_resultado='ESPN' if r.get('source','').startswith('https:') else r.get('source') or MISSING,
                           goles='sí' if goals else MISSING,tiros='sí' if shots else MISSING,
                           fecha_publicacion_goles_tiros=MISSING,once_acta='sí' if xi else MISSING,
                           fecha_once_previo=MISSING,fuentes_xG=' | '.join(xg_dates) or MISSING,
                           revision_xg_mind=xg_dates.get('XG Mind',MISSING),
                           entrega_11footy=xg_dates.get('11footy',MISSING),
                           parte_local=stamps[0] or MISSING,parte_visita=stamps[1] or MISSING,
                           fuente_bajas=NEWS[code],DT=MISSING,arbitro=MISSING,cuotas=MISSING))
    row=base(league,2026,'Panel 2026/27')
    row.update({f:count(n) for f,n in cnt.items()})
    row['disponibilidad']='Fechas por partido en disponibilidad.csv'
    return dates(row,[k[0] for k in results])


NEWS=dict(zip(LEAGUES,('PL Catalogue','Cadena SER','PlayerManager','Bundesliga','PSG',
                       'TopMarx Eredivisie','TopMarx Portugal','Anderlecht Online','Anadolu','Tipsbladet')))
LICENSE={'XG Mind':'CC BY 4.0','OpenFootball':'CC0','ESPN':'Permiso de reutilización ND',
         'Panel 2026/27':'Mixta por campo. Consultar FUENTES_V2.md'}


def main():
    a.CACHE=CACHE
    ctx=read(CACHE/'contexto.json')
    ext=read(CACHE/'complemento_ligas.json')
    xg=xg_history()
    rows,overview,detail=[],[],[]
    for folder,league in a.FOLDERS.items():
        code=folder[:3]
        for year in range(2023,2027):
            pool=[]
            for name,days in [('OpenFootball',open_scores(year,code)),('ESPN',espn(year,code))]:
                if not days:continue
                row=dates(base(league,year,name),days)
                row.update(partidos=len(days),goles=len(days))
                pool.append(row)
            sample=list(xg[code,year].values())
            if sample:
                row=dates(base(league,year,'XG Mind'),[r['match_date'] for r in sample])
                row['partidos']=len(sample)
                for field,cols in [('goles',('home_score','away_score')),('xG',('xg_home','xg_away')),
                                   ('tiros',('shots_total_home','shots_total_away'))]:
                    row[field]=count(sum(pair([r[k] for k in cols],field!='xG') for r in sample))
                pool.append(row)
            if year==2026:
                chosen=latest(folder,league,ctx,ext,detail)
                pool.append(chosen)
            else:
                chosen=max(pool,key=lambda r:(r['goles'] if r['goles']!=MISSING else -1,r['xG']!=MISSING,r['fuente']=='OpenFootball'),
                           default=None)
            assert chosen is not None
            overview.append(chosen)
            rows.extend(pool)
    assert len(overview)==40 and len(detail)==len({(r['liga'],r['fecha_partido'],r['local'],r['visitante']) for r in detail})
    table(HERE/'inventario.csv',overview)
    table(HERE/'por_fuente.csv',rows)
    table(HERE/'disponibilidad.csv',detail)
    report(overview,rows,detail)


def report(overview,rows,detail):
    current=[r for r in overview if r['temporada']=='2026/27']
    sums={k:sum(row[k] for row in current if row[k]!=MISSING) for k in FIELDS}
    print('2026/27',sums)
    info=['# Inventario v2 de las diez ligas europeas','',
        'Corte de la temporada al 22 de diciembre de 2026. Auditoría de disponibilidad, sin entrenamiento ni selección de variables.',
        '', '## Temporada 2026/27','',
        '| Liga | Partidos | Goles | xG | Tiros | Dos onces en acta | Bajas de ambos | Última fecha |',
        '|---|---:|---:|---:|---:|---:|---:|---|']
    for r in current:
        info.append('| '+' | '.join(str(r[k]) for k in ['liga','partidos','goles','xG','tiros','XI_acta','bajas_ambos','ultimo_partido'])+' |')
    info.append('| Total | '+' | '.join(str(sums[k]) for k in ['partidos','goles','xG','tiros','XI_acta','bajas_ambos'])+' | — |')
    dated=sum(r['revision_xg_mind']!=MISSING or r['entrega_11footy']!=MISSING for r in detail)
    print('xG con revision',dated)
    info+=['',f'De los {sums["xG"]} encuentros con xG, {dated} tienen una entrega o revisión fechada identificable. Solo se podría usar esa versión a partir del día siguiente al de esa revisión. No se conoce la hora de primera publicación del resto.',
          '', 'No se identificaron capturas de los dos onces confirmados anteriores al inicio, ni series verificables de entrenadores, árbitros o cuotas 1X2. Estos cuatro campos quedan como ND en cada liga y temporada. Los titulares del acta sirven para reconstruir la continuidad en encuentros posteriores. Los partes de bajas son recuentos de club, con definiciones distintas por fuente.',
          '', '## Temporadas anteriores','',
          'Cada celda muestra partidos con goles, xG y tiros en ese orden. Se indica la fuente de la fila con mayor cobertura de marcadores y se añade, cuando procede, la muestra de XG Mind en otra línea. Las muestras se solapan. No deben sumarse.',
          '', '| Liga | 2023/24 | 2024/25 | 2025/26 |','|---|---|---|---|']
    def fmt(r):
        return f"{r['fuente']} {r['goles']} / {r['xG']} / {r['tiros']}"
    for league in a.FOLDERS.values():
        cells=[]
        for r in overview:
            if r['liga']!=league or r['temporada']=='2026/27':continue
            cell=fmt(r)
            if r['fuente']!='XG Mind':
                for x in rows:
                    if x['fuente']=='XG Mind' and x['liga']==league and x['temporada']==r['temporada']:
                        cell+='<br>'+fmt(x)
            cells.append(cell)
        info.append('| '+league+' | '+' | '.join(cells)+' |')
    info+=['','## Cómo leer la cobertura','',
           'ND indica que falta evidencia. Cada número cuenta encuentros con datos válidos para los dos equipos. Una cifra de goles igual a cero sí cuenta como observada. Se mide cobertura del archivo y no se infiere que esté completa una temporada. Pueden incluirse fases de clasificación o eliminatorias según el proveedor.',
           '', 'En las temporadas anteriores los archivos identificados son retrospectivos. Se conocen las fechas de juego y de descarga, pero no se ha verificado la publicación de cada dato antes de un partido posterior. Los cortes mensuales de ESPN identifican encuentros terminados en tiempo reglamentario. En 2026/27 se usa la clave de liga, fecha, local y visitante del panel, con los alias daneses normalizados. No se suman copas ni duplicados.',
           '', 'La cobertura de bajas requiere un parte de cada equipo entre uno y diez días anteriores al partido. Se conserva el día del parte de cada lado. Una ausencia de parte no equivale a una plantilla sana. Un once exige once titulares distintos por equipo. El número de actuaciones por sí solo no identifica un once inicial.',
           '', 'Para decidir variables conviene distinguir la fuerza y forma histórica reconstruibles con goles de los campos con disponibilidad previa documentada. La ausencia de una fecha de publicación impide certificar una predicción histórica como si se hubiera emitido en directo.',
           '', '## Archivos de auditoría','',
           '- [Inventario de las 40 combinaciones de liga y temporada](inventario.csv)',
           '- [Cobertura independiente por fuente](por_fuente.csv)',
           '- [Fechas, partes y revisiones de los partidos del panel](disponibilidad.csv)',
           '- [Fuentes, licencias, alcance y método](FUENTES_V2.md)']
    (HERE/'INVENTARIO.md').write_text('\n'.join(info)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
