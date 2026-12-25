"""Una entrega contiene temporada, paneles, informes y únicamente nuevas emisiones."""
from pathlib import Path
import tempfile

from .. import registro as r, datos_ciclo as dc, jornada as j, politica as pol, puntuacion as met
from ..r1 import paralelo as r1
from .fuentes import (check, read, save, download, prepare_season, SEASON, UEFA)
from .avisos import notify, retry


def classify(source, rows):
    check(set(source)==set(dc.actual.FOLDERS),'Cobertura de ligas')
    clock=r.now()
    bases=r.wide(rows)
    sched,final,exclude,review=dc.verify(source,bases,clock)
    last=j.latest()
    if last:
        for k,score in read(last/'finales.json').items():
            check(k in final and list(final[k])==score,'Cambió un resultado adjudicado')
    rule=pol.policy()
    check(rule is not None,'Falta política')
    report=met.report(rows,final,rule,exclude,clock)
    return final,exclude,report


def identity_rows(items):
    by={}
    for item in items:
        key=r.ident(item)
        check(key not in by and key[3]!=key[4],'Identidad duplicada')
        by[key]=item
    return by


def all_games(s):
    return s['games']+s['historial']


def validate(previous,season,international,source):
    check(season['season']=='2026/27' and season['size']==100000,'Versión de temporada')
    prev=read(previous/SEASON if previous else r.BASE)
    data=identity_rows(all_games(season))
    check(len(data)==len(set(x['key'] for x in data.values())),'Claves de panel duplicadas')
    for key,g in identity_rows(all_games(prev)).items():
        if g.get('real') is None:continue
        check(key in data and data[key].get('real') and
              [x[0] for x in g['real']]==[x[0] for x in data[key]['real']],'Identidad o resultado histórico modificado')
    played={k for k,g in data.items() if g.get('real')}
    check(len(played)==season['count'],'Resultados nacionales incompletos')
    scores={(a,b,h,t):[s[0] for s in data[a,b,w,h,t]['real']] for a,b,w,h,t in played}
    # Filas sin estadísticas completas no pueden incorporarse como ceros.
    for f,bundle in source.items():
        for x in bundle['results']:
            if not all(str(x.get(k,'')).isdigit() for k in ['ft_home','ft_away']):continue
            fixture=(dc.actual.FOLDERS[f],*dc.actual.identity(f,x))
            if '2026-07-01'<=fixture[1]<=season['updated']:
                check(scores.get(fixture)==[int(x['ft_home']),int(x['ft_away'])],'Resultado nacional sin reconciliar')
    old=read(previous/'internacional.json' if previous else UEFA)
    for k in ('champions','europa','conference'):
        games=international['copas'][k]['partidos']
        fresh={g['id']:g for g in games}
        check(len(fresh)==len(games),'Identidad UEFA duplicada')
        for g in old['copas'][k]['partidos']:
            match=fresh.get(g['id'])
            check(match and match['ids']==g['ids'],'Cambió la identidad UEFA')
            if g['goles'] is not None:
                check((match['goles'],match['fecha'])==(g['goles'],g['fecha']),'Cambió el resultado UEFA')
    return data


def merge(base,latest,candidate,games,bases):
    panel=read(r.V2)
    archive=read(latest/'v2.json') if latest else panel
    prior=identity_rows(archive['juegos'].values())
    fresh=identity_rows(candidate['juegos'].values())
    oldextras=identity_rows(archive['extras'].values())
    newextras=identity_rows(candidate['extras'].values())
    combined={}
    extra={}
    # Mantener también la primera previsión de un aplazado aunque desaparezca del selector.
    for key,old in archive['juegos'].items():
        if r.gid(old) in bases or r.ident(old) in base:
            combined[key]=old
    for ident,g in games.items():
        k=g['key']
        item=newextras.get(ident)
        if item:
            if ident in oldextras:
                old=oldextras[ident]
                for kind in ('posesion','bandas'):
                    if old.get(kind):
                        item[kind]=dict(old[kind],real=item[kind].get('real'))
            extra[k]=item
        if g['jornada']<2:continue
        record=bases.get(r.gid(g))
        if record:
            row=prior.get(ident)
            check(row and r.prediction(row,record['V2']['version'])==record['V2'],
                  'La V2 emitida no coincide con el original')
        elif ident in base:
            row=base[ident]
        else:
            row=fresh.get(ident)
        if not row:continue
        check(row['hasta']<row['corte']<=g['fecha'] and len(row['marcadores'])==5,'Corte no válido')
        # Los identificadores de la capa visual pueden cambiar al pasar a historial.
        if ident not in prior or (ident not in base and not record):
            check(k not in combined,'Colisión de identificador')
            combined[k]=row
    check(len(identity_rows(combined.values()))==len(combined),'Partidos V2 duplicados')
    panel.update(juegos=combined,extras=extra,hasta=candidate['hasta'])
    panel['metodo'].update(corteExclusivo=candidate['corte'],partidosUEFA=candidate['uefa'])
    return panel


def parallel(tmp,rows,final,excluded):
    status=r1.run(False)
    if status['estado']!='pendiente':
        j.save(tmp/'decision_r1.json',dict(status,utc=r.iso(r.now())))
        return dict(estado=status['estado'],n=status['n'],nuevos=0)
    trials=r1.registered()
    bases=r.wide(rows)
    recap=r1.assess(trials,bases,final,excluded,r.now())
    check(len(trials)==len({t['id'] for t in trials}),'Duplicado R1')
    more=0
    if recap['estado']=='pendiente' and read(r1.HERE/'config.json')['registro_paralelo']:
        known={t['id'] for t in trials}|set(final)|excluded
        known.update(x['id'] for x in read(r1.OUT/'previas.json'))
        sched={tuple(x[:-1]):x[-1] for x in read(tmp/'calendario.json')}
        more=r1.emit(tmp/'r1.jsonl',bases,sched,known)
        paired={x['id'] for x in r.records(tmp/'r1.jsonl')}|known
        check(all(x['tipo']!='base' or x['id'] in paired for x in r.records(tmp/'eventos.jsonl')),
              'Falta la pareja R1')
    elif recap['estado']!='pendiente':
        j.save(tmp/'decision_r1.json',dict(recap,utc=r.iso(r.now())))
    return dict(recap,nuevos=more,registrados=len(trials)+more)

def guard_commit(tmp,clock=r.now):
    now=clock()
    emitted=r.records(tmp/'eventos.jsonl')
    for b in [x for x in emitted if x['tipo']=='base']+r.records(tmp/'r1.jsonl'):
        check(r.before(now,b['inicio']),'Comenzó la fecha de juego')
    if any(x['tipo']=='captura' for x in emitted):
        bases=r.wide(r.records()+emitted)
        check(all(now<r.parse(bases[x['id']]['inicio']) for x in emitted if x['tipo']=='captura'),
              'Cerró la captura antes de publicar')


def validate_delivery(tmp,bases,games):
    # Cargar desde el directorio aún invisible exactamente como lo hará la Mini App.
    from tools import admin_lab
    snapshot=tmp/SEASON
    v2=tmp/'v2.json'
    version=(snapshot.stat().st_mtime_ns,(v2.stat().st_mtime_ns,r.CFG.stat().st_mtime_ns,v2))
    data,index,_=admin_lab.archive(snapshot,version)
    check(data.get('v2Info',{}).get('partidos',0)>0,'Panel V2 vacío')
    check(data['actualizacionV2']['utc']==read(tmp/'actualizacion.json')['utc'],'Falta fecha del panel')
    for game in games:
        entry=bases.get(r.gid(game))
        if not entry:continue
        card=index[game['key']].get('v2')
        check(card and card['probabilidad']==entry['V2_cal']['probabilidad'] and
              card['estimacion']==entry['V2']['estimacion'] and
              [{k:v for k,v in x.items() if k!='escenario'} for x in card['marcadores']]==
              [{k:v for k,v in x.items() if k!='escenario'} for x in entry['V2']['marcadores']],
              'La vista difiere del registro')


def compact_snapshot(tmp):
    # Compresión transparente de los nuevos JSON grandes si el volumen es NTFS.
    # Nunca se usa sobre una entrega ya publicada.
    import os
    import subprocess
    if os.name!='nt':return
    tool=Path(os.environ['SystemRoot'])/'System32/compact.exe'
    try:
        subprocess.run([str(tool),'/C','/I','/Q',SEASON,'v2.json','fuente.json','internacional.json'],
                       cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                       timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError,subprocess.TimeoutExpired):
        pass  # Un volumen sin compresión admite los mismos archivos.


def stage(tmp,work,source,prices,alerts,score,stamp,previous,rows,season,panel,international):
    games=all_games(season)
    v=identity_rows(panel['juegos'].values())
    j.write_batch(tmp,source,prices,alerts,games,v,scored=score)
    extra=r.records(tmp/'eventos.jsonl')
    all_rows=rows+extra
    wide=r.wide(all_rows)
    result=parallel(tmp,all_rows,score[0],score[1])
    j.save(tmp/'evaluacion_r1.json',result)
    latest=max(g['fecha'] for g in games if g.get('real'))
    recap=dict(dia=season['updated'],resultadosHasta=latest,datos=stamp,
               uefa=panel['metodo']['partidosUEFA'],nacionales=season['count'],
               nuevas=sum(x['tipo']=='base' for x in extra),registradas=len(wide),
               puntuadas=score[2]['globales']['V2']['n'],nuevasR1=result['nuevos'],
               paresR1=result['n'],excluidas=len(score[1]))
    check(all(b['V2_cal']['probabilidad']==j.capas.calibrated(b['V2']['probabilidad'])
              for b in wide.values()),'Inconsistencia de calibración')
    j.save(tmp/'v2.json',panel)
    j.save(tmp/'internacional.json',international)
    recap['utc']=r.iso(r.now())
    season['actualizacionV2']={k:recap[k] for k in ('utc','resultadosHasta')}
    j.save(tmp/SEASON,season)
    j.save(tmp/'actualizacion.json',recap)
    compact_snapshot(tmp)
    validate_delivery(tmp,wide,games)
    guard_commit(tmp)


def reconcile(previous,work,source):
    mod=work/'modelo_europa'
    season=read(mod/'salida'/SEASON)
    international=read(mod/'internacional/salida/panel.json')
    games=validate(previous,season,international,source)
    fresh=read(work/'panel_nuevo.json')
    # Las previas históricas cerradas se conservan también cuando cambian las claves de la interfaz.
    reference=identity_rows(row for row in read(r.V2)['juegos'].values() if row['fecha']<='2026-12-22')
    panel=merge(reference,previous,fresh,games,r.wide(r.records()))
    return season,panel,international


def due(last,now):
    local=now.astimezone()
    slot=local.replace(hour=(local.hour//6)*6,minute=0,second=0,microsecond=0)
    return last<slot


def cycle(dry=False,missed=False):
    stage_name='inicio'
    try:
        with r.lock(r.REG.parent/'jornada.jsonl'):
            previous=r.entrega()
            if not dry:retry()
            if missed and previous:
                last=r.parse(read(previous/'actualizacion.json')['utc'])
                if not due(last,r.now()):
                    return {'omitida':'Actualización reciente'}
            with tempfile.TemporaryDirectory(prefix='v2-',dir=r.REG.parent,ignore_cleanup_errors=True) as folder:
                work=Path(folder)
                stage_name='descarga'
                source,prices,alerts,changes=download(work,r.flags()['cuotas'])
                stage_name='validación de identidades y puntuación'
                initial=r.records()
                scored=classify(source,initial)
                stage_name='cálculo nacional y UEFA'
                stamp=prepare_season(work,source,changes,previous)
                stage_name='control de la nueva V2'
                season,panel,intl=reconcile(previous,work,source)
                stage_name='registro de V2 y R1'
                with r.lock(r.REG),r.lock(r1.FILE):
                    rows=r.records()
                    if rows!=initial:scored=classify(source,rows)
                    def writer(tmp):
                        stage(tmp,work,source,prices,alerts,scored,stamp,previous,rows,season,panel,intl)
                    dest=j.atomic(work/'ensayo' if dry else r.LOTES,writer)
                    return read(dest/'actualizacion.json')
    except Exception as error:
        sent=False if dry else notify(stage_name)
        detail=type(error).__name__
        if not dry:
            with (r.REG.parent/'fallos_actualizacion.log').open('a',encoding='utf8') as f:
                f.write(f'{r.iso(r.now())} {stage_name} {detail} aviso={sent}\n')
        raise
