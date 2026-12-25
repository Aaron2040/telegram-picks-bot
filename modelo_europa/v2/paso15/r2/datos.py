"""Entradas congeladas. No se importan entrenadores ni se guardan datos de producción."""
from dataclasses import dataclass
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from .. import registro as r, capas as c, datos_ciclo as dc

HERE=Path(__file__).resolve().parent
RATES=r.MOD/'v2/paso13/resultados/modelos.npz'
VERSION='R2.1'
def require(ok,reason):
    if not ok:raise ValueError(reason)

def role(s):
    pos=s.split('-')[0]
    for i,group in enumerate((('G',),('CD','LB','RB','SW'),('LM','RM','CM','DM','AM','M'),('CF','F','LF','RF','RCF'))):
        if pos in group:return i
    raise ValueError('Posición inicial sin correspondencia')

@dataclass(frozen=True)
class Fixture:
    league:str
    day:str
    week:int
    home:str
    away:str
    @property
    def sides(self):return self.home,self.away
    @property
    def key(self):return (self.league,self.day,self.week,self.home,self.away)
    def prior(self,other):
        return self.league==other.league and other.day<self.day and other.week<self.week

@dataclass(frozen=True)
class Ref:
    mu:tuple
    uefa:tuple
    raw:tuple
    top:tuple
    through:str

@dataclass
class Sheet:
    xi:dict
    players:dict
    played:set

@dataclass
class Past:
    game:Fixture
    squads:tuple
    goals:tuple
    base:Ref|None

def sign_probs(mat):
    return np.bincount(c.MASK.ravel(),mat.ravel(),minlength=3)

def load():
    cfg=r.flags()
    require(cfg['calibrar'] and not cfg['goles'] and not cfg['top3'],'Cambió la referencia activa')
    games,panel=r.source()
    final={Fixture(*r.ident(g)):tuple(int(row[0]) for row in g['real']) for g in games if g.get('real') is not None}
    targets={g for g in final if g.week>=2}
    source={}
    with np.load(RATES,allow_pickle=False) as file:
        arr={k:file[k] for k in ('jornada','liga','fecha','equipos','real','V2_uefa_goles','V2_panel_goles')}
        for i,week in enumerate(arr['jornada']):
            g=Fixture(str(arr['liga'][i]),str(arr['fecha'][i]),int(week),*map(str,arr['equipos'][i]))
            require(g not in source and g in targets and final[g]==tuple(arr['real'][i]),'Cruce de marcadores inválido')
            z=panel[g.key]
            require(z['hasta']<z['corte']<=g.day,'Referencia fuera de corte')
            goals=tuple(float(x[0]) for x in z['estimacion'])
            odds=tuple(float(x) for x in arr['V2_uefa_goles'][i])
            raw=tuple(z['probabilidad'])
            scores=tuple((x['local'],x['visita']) for x in z['marcadores'][:3])
            require(np.allclose(arr['V2_panel_goles'][i],goals,rtol=0,atol=1e-9),'Difieren las intensidades')
            require(np.allclose(sign_probs(c.poisson(odds)),raw,rtol=0,atol=1e-9),'No coincide la terna UEFA')
            require(tuple(c.leading(c.poisson(goals),3))==scores,'No coincide la lista del panel')
            source[g]=Ref(goals,odds,raw,scores,z['hasta'])
    require(set(source)==targets and len(targets)==1320,'El corte solicitado ya no coincide con el archivo')
    by={(g.league,g.day,*g.sides):g for g in final}
    require(len(by)==len(final),'Dos partidos sin identidad única')
    players=defaultdict(lambda:[{},{}])
    issue=Counter()
    for folder,league in dc.actual.FOLDERS.items():
        for x in dc.actual.read(folder,'players'):
            g=by.get((league,*dc.actual.identity(folder,x)))
            if g is None:continue
            if x.get('gw') and int(x['gw'])!=g.week:
                issue[g]+=1
                continue
            if not x.get('player_id') or x.get('side') not in ('A','H') or x.get('starter') not in ('0','1'):continue
            side=players[g][int(x['side']=='A')]
            pid=x['player_id']
            val=(x['name'],x['starter']=='1',x.get('position') or '',x.get('minutes'))
            if pid in side and side[pid]!=val:issue[g]+=1
            side[pid]=val
    sheets={};excluded=[]
    for g in sorted(final,key=lambda x:x.key):
        xi=[]
        for side in players[g]:
            line={p:role(v[2]) for p,v in side.items() if v[1]}
            played={p for p,v in side.items() if v[1] or (v[3] not in (None,'') and float(v[3])>0)}
            if len(line)==11 and list(line.values()).count(0)==1:
                xi.append(Sheet(line,{p:v[0] for p,v in side.items()},played))
        if issue[g] or len(xi)!=2 or set(xi[0].xi)&set(xi[1].xi):
            excluded.append(dict(liga=g.league,fecha=g.day,jornada=g.week,local=g.home,visita=g.away,filas_conflicto=issue[g]))
            continue
        sheets[g]=tuple(xi)
    return source,final,sheets,excluded
