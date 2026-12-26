"""Inferencia previa sobre el corte congelado de X5.1. Sin validación ni selección histórica."""
from datetime import date
from pathlib import Path
import csv
import json
import sqlite3

import numpy as np

from .. import capas, registro as r
from ..r4 import motor as r4, ajuste
from ..x1.fuentes import CODE, norm
from .modelo import predecir

STEP = Path(__file__).resolve().parent.parent
CUT = '2026-12-22'
HU = STEP/'historico_unificado/privado/historial.sqlite'
T = STEP/'x4/ampliacion/privado/ajustes.json'
RATES = STEP/'r4/resultado/cortes.csv'
FC = STEP/'selector_2627/privado'


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def intensidades(p):
    """Invertir la terna UEFA cruda archivada. No hay resultados en este cálculo."""
    def signs(z):
        m = capas.poisson(np.exp(z))
        return np.bincount(capas.MASK.ravel(),m.ravel(),minlength=3)
    z = np.log([1.45,1.15])
    for _ in range(24):
        q = signs(z)
        if np.max(abs(q-p)) < 1e-11:
            return np.exp(z)
        jac = np.stack([(signs(z+v)-q)[:2]/1e-6 for v in np.eye(2)*1e-6],1)
        z -= np.linalg.solve(jac,(q-p)[:2]).clip(-.6,.6)
    raise ValueError('No se recuperan las intensidades UEFA')


def fixed_rates():
    with RATES.open(encoding='utf-8-sig') as f:
        row = list(csv.DictReader(f))[-1]
    require(row['hasta'] < row['fecha'] <= CUT, 'Corte de R4 fuera del sello')
    labels = ['min_'+k for k in ajuste.NAMES]+['perdiendo','ganando','inferioridad','superioridad']
    beta = np.log([float(row[k]) for k in labels])
    rates = np.exp(ajuste.DESIGN@beta).reshape(8,3,3)*ajuste.LENGTHS[:,None,None]/92
    share = np.array([float(row['peso_roja_'+k]) for k in ajuste.NAMES])
    return ajuste.Rates(beta,rates,share)


def r4_sign(base,params):
    raw = base['V2']
    red = [float(x[6]) for x in raw['estimacion']]
    mu = intensidades(np.array(raw['probabilidad']))
    grid = r4.propagate([mu],red,params)[0][0]
    return capas.calibrated(np.bincount(capas.MASK.ravel(),grid.ravel(),minlength=3))


def history():
    db = sqlite3.connect(HU.as_uri()+'?mode=ro',uri=True)
    try:
        sql = """SELECT p.temporada,p.fecha,p.competicion,p.jornada,p.local,p.visita,e.*
                 FROM partidos p JOIN equipo e ON e.id=p.id WHERE p.tipo='liga'
                 AND p.temporada IN (2023,2024,2026) AND p.fecha<=? ORDER BY p.id,e.lado"""
        raw = db.execute(sql,(CUT,)).fetchall()
        events = db.execute("""SELECT fecha,local,visita FROM partidos WHERE tipo!='liga'
                            AND temporada=2026 AND fecha<=?""",(CUT,)).fetchall()
    finally:
        db.close()
    history = []
    for a,b in zip(raw[::2],raw[1::2],strict=True):
        require(a[:7]==b[:7] and a[4]==a[8] and b[5]==b[8],'HU sin par')
        history.append((a[:6],np.asarray([a[10:],b[10:]],float)))
    return history,events


def hu_estimates(data,fixture):
    """Ramas HU sin volver a ajustar el núcleo de goles. Solo cantidades necesarias."""
    league,day,week,home,away = fixture
    lg = CODE[league]
    teams = [lg+'/'+norm(t) for t in (home,away)]
    cut = date.fromisoformat(day).toordinal()
    past,events = data
    out = {}
    for use_history,name in [(False,'HU-L-H'),(True,'HU-H-V2')]:
        rows = [(m,v) for m,v in past if (use_history or m[0]==2026) and m[1]<day
                and (m[2]!=lg or (m[3] or 0)<week)]
        local = [(cut-date.fromisoformat(m[1]).toordinal(),v) for m,v in rows if m[2]==lg]
        y = np.array([v for age,v in local if age<=1100])
        w = np.exp2(-np.array([age for age,v in local if age<=1100])/365)[:,None,None]
        with np.errstate(invalid='ignore',divide='ignore'):
            mu = np.nansum(y*w,0)/np.sum(w*np.isfinite(y),0)
            if not np.isfinite(mu).all():
                mu = np.where(np.isfinite(mu),mu,np.nanmean([v for m,v in rows],axis=0))
        estimates = []
        for j,t in enumerate(teams):
            pairs = [(date.fromisoformat(m[1]).toordinal(),int(m[5]==t),v)
                     for m,v in rows if t in m[4:6]]
            if not pairs:
                break
            half,shrink = (365,10) if use_history else (110,5)
            weight = np.array([np.exp2((dt-cut)/half)*(1 if i==j else .65)
                               for dt,i,v in pairs])[:,None,None]
            values = np.array([v[[i,1-i]] for dt,i,v in pairs])
            estimates.append((np.nansum(values*weight,0)+shrink*mu[[j,1-j]])/
                             (np.sum(np.isfinite(values)*weight,0)+shrink))
        if len(estimates)!=2:
            continue
        a,b = estimates
        result = np.array([(a[0]+b[1])/2,(b[0]+a[1])/2])
        result[:,2] = result[:,2].clip(max=result[:,1])
        result[:,10] *= 100/result[:,10].sum()
        out[name] = result
        # Sin encuentros intermedios la corrección por carga de HU-C-H es cero.
        if use_history and not any(0<cut-date.fromisoformat(d).toordinal()<=14 and
                                   (h in teams or v in teams) for d,h,v in events):
            out['HU-C-H'] = np.maximum(result,.01)
    return out


def past_features():
    from ..selector_2627 import selector as fc
    import datos_fc as df
    folder = STEP.parents[2]/read(STEP/'mercado_2627/privado/corte.json')['dir']
    require(folder.resolve().is_relative_to(STEP.parents[2]),'Ruta del corte')
    season = read(folder/'temporada_2627.json')
    require(season['season']=='2026/27','Temporada incorrecta')
    games = sorted([g for g in season['games']+season['historial'] if g.get('real')
                    and '2026-07-01'<=g['fecha']<=CUT],key=lambda g:g['fecha'])
    travel = df.cup_away({t for g in games for t in (g['local'],g['visita'])})
    team,squads = df.load_raw(games)
    market = df.ref.ext()
    xgm = read(df.OM/'complemento_ligas.json')['xg']
    ctx = read(df.OM/'contexto.json')['matches']
    folders = {lg:k for k,lg in df.actual.FOLDERS.items()}
    raw = {z['id']:z for z in read(df.P/'entradas.json')}
    items = []
    for g in games:
        lg,d,w,h,a = key = r.ident(g)
        y = tuple(t[0] for t in g['real'])
        fresh = [None,None]
        if w>=2:
            old = raw[r.gid(g)]
            real,q,_ = market.get((lg,d,norm(h),norm(a)),(None,None,0))
            if q is not None and real==y:
                delta = q-old['base']['p']
                fresh = [float(3*delta[2*i]+delta[1]) for i in range(2)]
        xg = df.xg(folders[lg],key,y,xgm,ctx)
        row = team.get(key)
        passing = None
        if row and all(str(row.get(s+k)).isdigit() for s in ['home','away'] for k in ['_passes','_passes_acc']):
            values = np.array([[int(row[s+'_passes']),int(row[s+'_passes_acc'])] for s in ('home','away')])
            if (values[:,0]>0).all() and (values[:,1]<=values[:,0]).all():
                passing = values
        sides = [dict(d=d,a=g['real'][i],b=g['real'][1-i],wide=df.width(row),i=i,xg=xg,
                      own=(g.get('autogoles') or [None,None])[i],xi=df.validate_xi(squads[key][i]),
                      m=fresh[i],passes=passing) for i in range(2)]
        items.append((key,sides))
    return df,fc,items,travel


def quantities(data,base,extra):
    df,fc,items,travel,hu,tparams,coeff = data
    lg,day,w,h,a = key = base['partido']
    prior = np.array([list(row)+[extra[k]['previsto'][i] if extra.get(k,{}).get('previsto') else None
                                 for k in ('posesion','bandas')]
                      for i,row in enumerate(base['V2']['estimacion'])],float)
    v2 = dict(probabilidad=base['V2_cal']['probabilidad'],estimacion=prior,
              marcadores=[[m['local'],m['visita']] for m in base['V2']['marcadores'][:3]])
    pool = hu_estimates(hu,key)
    hybrid = prior.copy()
    hybrid[:,:10] = base['H']['estimacion']
    pool['H'] = hybrid
    past = [(k,ss) for k,ss in items if k[0]==lg and k[1]<day and k[2]<w]
    signals = df.controls(past,lg,day,w,(h,a),travel)
    if all(k[2]<w for k,_ in items if k[0]==lg):
        for k in ('D','M'):
            par = coeff[k]
            if k in signals and par:
                pool['FC1-'+k] = fc.fc.apply(np.array(signals[k]),prior,
                                            dict(par,weights=np.array(par['weights'])))
        pool['FC3'] = np.array(fc.predict_future(day,lg,w,v2,signals)['estimacion'],float)
    circulation = []
    for club in (h,a):
        prev = [(ss[0]['passes'],int(k[4]==club)) for k,ss in past if club in k[3:]]
        ok = [p[[j,1-j]] for p,j in prev[-5:] if p is not None]
        if len(ok)<3:
            break
        pair = np.mean(ok,axis=0)
        circulation.append(np.column_stack((pair[:,1],1-pair[:,1]/pair[:,0])))
    if len(circulation)==2:
        xx = np.array([[*circulation[i][0],*circulation[1-i][1]] for i in range(2)])
        center,scale,beta = tparams
        z = (xx-center)/scale
        estimate = prior.copy()
        estimate[0,10] = np.clip(prior[0,10]+(z[0]-z[1])@beta,0.,100.)
        estimate[1,10] = 100-estimate[0,10]
        pool['X42-T'] = estimate
    return v2,pool


def prepare():
    par = read(FC/'parametros.json')
    require(par['hasta']==CUT,'Corte FC')
    params = [p for p in read(T)['ajustes']['T'] if p['campo']==10][-1]
    require(params['ultimo']<params['corte']<=date.fromisoformat(CUT).toordinal(),'Corte X4')
    return fixed_rates(),(*past_features(),history(),np.array(params['parametros']),par['factores'])


def forecast(state,base,extra,prices):
    require(max(base[k]['hasta'] for k in ('H','V2'))<=CUT<base['partido'][1],'Corte posterior')
    v2,pool = quantities(state[1],base,extra)
    return predecir(v2,pool.get,r4=r4_sign(base,state[0]),cuotas=prices)
