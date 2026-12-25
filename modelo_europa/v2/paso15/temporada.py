"""Control de identidad entre campañas. Nunca sustituye la copia del modelo base."""
import argparse,csv,io,json,os,tempfile
from pathlib import Path
from datetime import date
from . import registro as r,datos_ciclo as dc
import previa_fuentes as pf

HISTORY=r.MOD/'datos'/'historial_cerrado'
def compare(old,new,aliases):
    if not old or not new or not all(isinstance(x,str) and x.strip() for x in [*old,*new,*old.values(),*new.values()]):
        raise ValueError('Identidades incompletas')
    if set(new)!=set(aliases) or len(set(aliases.values()))!=len(new) or not all(aliases.values()):
        raise ValueError('Faltan nombres o hay dos equipos con el mismo alias')
    if len(set(new.values()))!=len(new) or len(set(old.values()))!=len(old):
        raise ValueError('Club duplicado')
    return {'altas':{i:new[i] for i in sorted(new.keys()-old.keys())},
            'salidas':{i:old[i] for i in sorted(old.keys()-new.keys())},
            'renombres':{i:[old[i],new[i]] for i in sorted(old.keys()&new.keys()) if old[i]!=new[i]},
            'clubes':len(new)}

def audit():
    games,_=r.source()
    ids=pf.club_ids(games)
    tables=json.loads((r.MOD/'internacional/salida/panel.json').read_bytes())['ligas']
    rows=[];diff={}
    for league,code in pf.TOUR.items():
        prior={}
        for file in sorted(pf.DIR.glob(code+'_??????.json')):
            for _,kick,pair,score,names in json.loads(file.read_bytes())['rows']:
                if '2025-07'<=kick<'2026-07' and score:prior.update(zip(pair,names))
        table=tables[league]['tabla']
        new={str(x['id']):x['equipo'] for x in table}
        if len(new)!=len(table):raise ValueError('IDs duplicados en '+league)
        teams={g[k] for g in games if g['liga']==league for k in ('local','visita')}
        aliases={i:ids.get(i) for i in new}
        if set(aliases.values())!=teams:raise ValueError('Falta correspondencia en '+league)
        result=compare(prior,new,aliases)
        diff[league]=result
        for i in sorted(new.keys()|prior.keys()):
            rows.append([league,i,prior.get(i),new.get(i),aliases.get(i),
                'alta' if i not in prior else 'salida' if i not in new else 'continúa'])
    return diff,rows

def validate(doc,clock):
    year=doc['inicioTemporada']
    if type(year)!=int or year<2026 or set(doc['ligas'])!=set(r.FOLDERS.values()):raise ValueError('Se requieren las diez ligas')
    if not doc.get('fuente') or not doc.get('fuenteSiguiente'):raise ValueError('Se requieren fuentes')
    if not r.parse(doc['cierreUTC'])<=clock<r.parse(doc['primeraJornadaUTC']):raise ValueError('Fuera del periodo de transición')
    out={}
    for league,x in doc['ligas'].items():
        if x['pendientes']!=0 or x['cerrada'] is not True or len(x['partidos'])!=x['esperados'] or not x['partidos']:
            raise ValueError('Temporada incompleta en '+league)
        check=compare(x['equipos'],x['siguiente'],x['aliasSiguiente'])
        if set(check['altas'])!=set(x['ascendidos']) or set(check['salidas'])!=set(x['descendidos']):
            raise ValueError('Revisar ascensos y descensos de '+league)
        seen=set();played=set()
        for g in x['partidos']:
            day=date.fromisoformat(g['fecha'])
            if not date(year,7,1)<=day<date(year+1,7,1) or day>r.parse(doc['cierreUTC']).date():raise ValueError('Fecha inválida')
            pair=g['localId'],g['visitaId']
            key=day,*pair
            if key in seen or pair[0]==pair[1] or not set(pair)<=x['equipos'].keys():raise ValueError('Identidad ambigua')
            if len(g['goles'])!=2 or any(type(y)!=int or y<0 for y in g['goles']):raise ValueError('Marcador inválido')
            played.update(pair);seen.add(key)
        if played!=set(x['equipos']):raise ValueError('Falta un club en el historial')
        out[league]=check
    return out

def close(doc,history=HISTORY,clock=r.now):
    check=validate(doc,clock())
    name=str(doc['inicioTemporada'])
    with r.lock(history/'cierre.jsonl'):
        dest=history/name
        if dest.exists():raise FileExistsError('Temporada ya cerrada')
        with tempfile.TemporaryDirectory(dir=history) as tmp:
            p=Path(tmp)/'cierre';p.mkdir()
            (p/'temporada.json').write_text(json.dumps(doc,ensure_ascii=False,allow_nan=False),encoding='utf8')
            (p/'control.json').write_text(json.dumps(check,ensure_ascii=False),encoding='utf8')
            p.rename(dest)
        return dest

def run():
    diff,rows=audit()
    out=r.HERE/'resultados'/'clubes_2526_2627.csv'
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8-sig',newline='',dir=out.parent,delete=False) as f:
        writer=csv.writer(f);writer.writerow(['Liga','ID ESPN','Nombre 2025/26','Nombre 2026/27','Alias del modelo','Cambio']);writer.writerows(rows)
    os.replace(f.name,out)
    print('Clubes / altas / salidas',sum(x['clubes'] for x in diff.values()),sum(len(x['altas']) for x in diff.values()),sum(len(x['salidas']) for x in diff.values()))
    pending=len(json.loads((r.lotes()[-1]/'calendario.json').read_bytes())) if r.lotes() else len(r.calendar())
    print('Calendario restante en archivo',pending,'partidos. No se ha cerrado 2026/27.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cerrar',type=Path)
    args=parser.parse_args()
    if args.cerrar:print(close(json.loads(args.cerrar.read_bytes())))
    else:run()
