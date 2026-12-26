"""Adaptadores de solo lectura para las predicciones congeladas de 2026/27."""
import csv
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

import numpy as np
from ..x1.fuentes import CODE, FD, norm
from .mercado import fit

HERE = Path(__file__).resolve().parent
STEP = HERE.parent
HU = STEP/'historico_unificado/privado'
MARKET = STEP/'mercado_2627/privado'


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(path):
    return json.loads(path.read_bytes())


def archive(name):
    with np.load(STEP/(name+'.npz'), allow_pickle=False) as f:
        return dict(f)


def rows(path, encoding='utf-8-sig'):
    try:
        text = path.read_text(encoding=encoding)
    except UnicodeDecodeError:
        text = path.read_text(encoding='cp1252')
    return list(csv.DictReader(text.splitlines()))


def ordered(key, items):
    mapping = {r['id']:r for r in items}
    check(len(mapping)==len(items)==len(key) and set(mapping)==set(key),'Identidades inconsistentes')
    return [mapping[k] for k in key]


def current():
    a = archive('x4/privado/datos')
    ids = a['id']
    panel = ordered(ids,rows(STEP/'r4/resultado/partidos.csv'))
    check(len(panel)==1320 and len(set(ids))==1320,'Se esperaba la muestra completa')
    for i,r in enumerate(panel):
        check('2026-07-01'<=r['fecha']<='2026-12-22' and r['corte_base']<r['fecha']
              and date.fromisoformat(r['fecha']).toordinal()==a['d'][i]
              and CODE[r['liga']]==a['lg'][i] and int(r['jornada'])==a['w'][i]>=2,
              'Corte R4 incorrecto')
        np.testing.assert_equal(np.array(r['real'].split('-'),int),a['y'][i,:,0])
    def sign(k):
        return np.array([[float(r[k+'_'+s]) for s in ('p1','px','p2')] for r in panel])
    np.testing.assert_allclose(sign('v'),a['p'],atol=1e-10)
    a['r4'] = sign('r')
    alt = archive('x4/privado/E')
    a['backup'] = alt['s'][:,:,0]
    a['backup3'] = alt['top']
    return a,panel


def offers_for(panel):
    aliases = load(STEP/'historicos/alias.json')
    extra = load(STEP/'mercado_2627/clubes.json')
    by_key = {(CODE[r['liga']],r['fecha'],norm(r['local']),norm(r['visita'])):i
              for i,r in enumerate(panel)}
    check(len(by_key)==len(panel),'Colisión de identidades')
    offers = {}
    for league,code in FD.items():
        if code=='DNK':
            continue
        def club(t):
            return aliases[code].get(t,norm(extra.get(code,{}).get(t,t)))
        for r in rows(MARKET/(code+'.csv')):
            day = datetime.strptime(r['Date'],'%d/%m/%Y').date().isoformat()
            check(r['Div']==code and '2026-07-01'<=day<'2027-07-01','Archivo fuera de temporada')
            i = by_key.get((league,day,club(r['HomeTeam']),club(r['AwayTeam'])))
            if i is None:
                continue
            raw = [r[col] for col in ('AvgH','AvgD','AvgA','Avg>2.5','Avg<2.5')]
            if not all(raw) or min(map(float,raw))<=1:
                continue
            check(i not in offers,'Mercado duplicado')
            offers[i] = list(map(float,raw))
    check(len(offers)==1222,f'Cobertura M1 inesperada ({len(offers)})')
    return offers


def market(panel):
    offers = offers_for(panel)
    _,mat,res = fit(list(offers.values()),-.07)
    return np.array(list(offers)),mat,res


def historical(a,panel,pool):
    # El histórico unificado está en otro orden. Reconstruir la clave, sin unir por posición.
    uri = (HU/'historial.sqlite').as_uri()+'?mode=ro'
    con = sqlite3.connect(uri,uri=True)
    try:
        games = con.execute("""SELECT fecha,competicion,jornada,local,visita FROM partidos
                               WHERE temporada=2026 AND tipo='liga' AND jornada>=2 ORDER BY id""").fetchall()
    finally:
        con.close()
    pos = {key:i for i,key in enumerate(games)}
    check(len(pos)==len(games)==len(panel),'Histórico ambiguo')
    idx = [pos[(r['fecha'],lg,w,lg+'/'+norm(r['local']),lg+'/'+norm(r['visita']))]
           for r,lg,w in zip(panel,a['lg'],a['w'].tolist())]
    check(len(set(idx))==len(panel),'Cruce HU incompleto')
    for code in 'LHC':
        source = archive('historico_unificado/privado/prueba'+code)
        for k,k0 in [('day','d'),('league','lg'),('week','w')]:
            np.testing.assert_equal(source[k][idx],a[k0])
        valid = np.isfinite(a['y'])
        np.testing.assert_allclose(source['y'][idx][valid],a['y'][valid])
        check((source['last']<source['day']).all(),'Corte histórico inválido')
        for j,label in enumerate(('V2','H','FC3','X2')):
            pool['HU-'+code+'-'+label] = source['stats'][idx,j]
    x3 = archive('x3/privado/x3')
    check((x3['last'][idx]<a['d']).all(),'Corte X3')
    pool['X3'] = x3['stats'][idx]


def candidates(a,panel):
    ids = a['id']
    pool = {'V2':a['s']}
    data = ordered(ids,load(STEP/'factores_2627/privado/entradas.json'))
    check(all(g['cut']==g['day']==r['fecha'] and g['w']==int(r['jornada'])
              for g,r in zip(data,panel)),'Corte del archivo FC')
    np.testing.assert_allclose(np.asarray([g['prior'] for g in data],float),a['s'])
    cut = STEP.parents[2]/load(MARKET/'corte.json')['dir']
    check(cut.resolve().is_relative_to(STEP.parents[2]),'Corte fuera del proyecto')
    raw = load(cut/'temporada_2627.json')
    check(raw['season']=='2026/27','Panel inesperado')
    games = {(g['liga'],g['fecha'],g['jornada'],g['local'],g['visita']):g['movil']
             for g in raw['historial']+raw['games'] if g.get('real') and g['jornada']>=2}
    check(len(games)==len(panel),'Archivo Híbrido incompleto')
    hybrid = a['s'].copy()
    for i,r in enumerate(panel):
        m = games[r['liga'],r['fecha'],int(r['jornada']),r['local'],r['visita']]
        check(max(m['hasta'],m['corteMovil']['fecha'])<r['fecha'],'Corte Híbrido')
        hybrid[i,:,:10] = m['medias']
    pool['H'] = hybrid
    for k,folder in [('FC2','combinado_2627'),('FC3','selector_2627')]:
        records = ordered(ids,load(STEP/folder/'privado/comparacion.json'))
        pool[k] = np.asarray([g['cronologico']['estimacion'] for g in records],float)
    x2 = archive('x2/privado/auditoria_x2')
    np.testing.assert_equal(x2['ids'],ids)
    check((x2['last']<a['d']).all(),'Corte X2')
    pool['X2'] = x2['stats']
    historical(a,panel,pool)
    loc = {k:i for i,k in enumerate(ids)}
    for g in load(STEP/'factores_2627/privado/pronosticos.json'):
        k = 'FC1-'+g['factor']
        if k not in pool:
            pool[k] = a['s'].copy()
        pool[k][loc[g['id']]] = g['estimacion']
    for folder,prefix,keys in [('x4','X41-','ABCDE'),('x4/ampliacion','X42-','ATIUX')]:
        ctx = archive(folder+'/privado/datos')
        np.testing.assert_equal(ctx['id'],ids)
        for k in keys:
            pool[prefix+k] = archive(folder+'/privado/'+k)['s']
    return pool
