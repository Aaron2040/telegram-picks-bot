"""Diagnóstico de sensibilidad, sin ajuste de parámetros, entrenamiento ni nuevas emisiones."""
from pathlib import Path
import csv,json,re,sys
from statistics import mean
from collections import defaultdict,Counter
from . import registro as r, datos_ciclo as dc, politica as pol, cierre
mod=r.MOD
root=mod.parent
lab=root/'webapp/lab'
def read(p):return json.loads(p.read_bytes())
def txt(p):return p.read_text(encoding='utf8')
def demo():
    a=dc.actual;f='ENG_1_premier-league'
    games,v=r.source()
    g=next(g for g in games if g['fecha']=='2026-12-26' and g['local']=='Aston Villa')
    allplayers=a.read(f,'players')
    previous={a.identity(f,y):y for y in a.read(f,'results') if y['date']<g['fecha'] and int(y['gw'])<g['jornada'] and y['date']<='2026-12-22'}
    roster=defaultdict(lambda:defaultdict(list));by=defaultdict(lambda:defaultdict(dict))
    for x in allplayers:
     key=a.identity(f,x)
     if key not in previous:continue
     team=key[1 if x['side']=='H' else 2]
     if team not in (g['local'],g['visita']):continue
     roster[team][x['player_id']].append(x)
     by[team][key][x['player_id']]=x
    import numpy as np
    import copas
    from modelo_europa.v2.paso15 import capas as c
    frozen=r.wide(r.records())[r.gid(g)]
    clubs=read(mod/'v2/paso13/resultados/v2_cierre.json')
    adj=read(mod/'v2/paso13/resultados/h_cierre.json')
    cut=clubs['corte']
    assert cut==adj['corte'] and cut<g['fecha'] and g['movil']['hasta']<cut
    rates=clubs['ligas'][g['liga']]
    attackL,defL=rates['equipos']['astonvilla']
    attackV,defV=rates['equipos']['leeds']
    raw=np.exp(np.array(rates['inicio'][:2])+[attackL+defV,attackV+defL])
    panel=read(mod/'internacional/salida/panel.json')
    mapping={num:name for name,num in re.findall(r'"([^"]+)": \[(\d+),',txt(lab/'clubes.js'))}
    cups=defaultdict(list)
    for team,history in copas.read_cups(a,games)[0].items():
     cups[team]=[x for x in history if not x[1].startswith('UEFA') and x[0]<cut]
    for kind,cup in [('champions','UEFA_1_champions-league'),('europa','UEFA_1_europa-league'),('conference','UEFA_1_conference-league')]:
     for x in panel['copas'][kind]['partidos']:
      if x['goles'] is None or x['fecha']>=cut:continue
      clubs2=[mapping.get(y,'uefa:'+y) for y in x['ids']]
      stats=np.array([[x['goles'][i]]+(x['stats'][i][:4] if x.get('stats') else [np.nan]*4) for i in range(2)],float)
      for i,t in enumerate(clubs2):cups[t].append((x['fecha'],cup,clubs2[1-i],stats[[i,1-i]]))
    for hist in cups.values():hist.sort(key=lambda x:x[0])
    features,_=copas.build_row(dict(g,fecha=cut),cups)
    archive=root/'informes/revision_j2/copia/modelo_europa'
    fixture=next(x for x in read(archive/'salida/temporada_2627.json')['games'] if r.ident(x)==r.ident(g))
    assert fixture['movil']['hasta']<cut
    mu=np.asarray(fixture['movil']['medias'])[:,0]
    beta=np.array(adj['beta'])
    hybrid=np.maximum(.1,mu+np.clip(features[:,0,:]@beta,-.25,.25)*copas.SCALE[0])
    base=raw**.75*hybrid**.25
    def probs(mu):
     mat=c.poisson(mu)
     return np.bincount(c.MASK.ravel(),mat.ravel(),minlength=3)
    assert np.allclose(probs(base),frozen['V2']['probabilidad'],atol=1e-10,rtol=0)
    assert np.allclose(c.calibrated(probs(base)),frozen['V2_cal']['probabilidad'],atol=1e-10,rtol=0)
    scoreMu=np.array([x[0] for x in frozen['V2']['estimacion']])
    teams=[g['local'],g['visita']]
    xi=[x['titulares'] for x in fixture['movil']['previaXI']['equipos']]
    assert xi==[x['titulares'] for x in g['movil']['previaXI']['equipos']]
    players=[];high={}
    for i,team in enumerate(teams):
     assert len(by[team])==16 and all(sum(x['starter']=='1' for x in row.values())==11 for row in by[team].values())
     for pid,xs in roster[team].items():
        last=max(xs,key=lambda x:x['date']);name=last['name']
        used=[p for p in xs if int(p.get('minutes') or 0)>0 or p['starter']=='1']
        starts=[p for p in xs if p['starter']=='1']
        def total(field):
            return sum(int(y[field]) for y in used) if used and all(y.get(field) not in (None,'') for y in used) else None
        pos=Counter(p['position'] for p in starts)
        row=dict(equipo=team,jugador=name,probable='Sí' if name in xi[i] else 'No',
            partidos=len(used),titular=len(starts),suplente_utilizado=len(used)-len(starts),
            sin_ser_titular=len(by[team])-len(starts),ultima_ficha=last['date'],posicion_inicial_mas_frecuente=pos.most_common(1)[0][0] if pos else None,
            minutos=total('minutes'),goles=total('goals'),remates=total('shots'),a_puerta=total('sot'),
            asistencias=total('assists'),faltas=total('fouls_committed'))
        players.append(row)
     high[team]=dict(partidos=len(by[team]),jugadores=len(roster[team]),sin_contraste=sum(x['titular'] in [0,16] for x in players if x['equipo']==team))
    # Comparación descriptiva, nunca se usan los goles del partido objetivo.
    sub=['Alysson','Emiliano Buendía']
    assert sub[0] in xi[0] and sub[1] not in xi[0]
    xg=read(a.CACHE/'contexto.json')['matches'][f]
    samples=[[],[]];detail=[]
    for key,group in sorted(by['Aston Villa'].items()):
     starters={p['name'] for p in group.values() if p['starter']=='1'}
     flags=[s in starters for s in sub]
     stat=xg['|'.join(key)]
     assert stat['source']=='PL Catalogue'
     ix=0 if key[1]=='Aston Villa' else 1
     value=stat['xg'][ix]
     assert value is not None and key[0]<cut
     if sum(flags)==1:samples[flags.index(True)].append(value)
     detail.append(dict(fecha=key[0],jornada=previous[key]['gw'],local=key[1],visita=key[2],xG_Aston_Villa=value,
                        Alysson=int(flags[0]),Buendia=int(flags[1]),grupo=sub[flags.index(True)] if sum(flags)==1 else 'ambos' if all(flags) else 'ninguno'))
    means=[mean(x) for x in samples]
    # Un único supuesto de sensibilidad. Aplicar la proporción de medias observadas
    # al componente H de ataque local, con los demás factores congelados.
    scale=np.array([(means[1]/means[0])**.25,1.])
    scenario=c.calibrated(probs(base*scale))
    summary=dict(fixture=frozen['partido'],inicio=frozen['inicio'],emitido=frozen['emitido'],corte=cut,
     baseMarcador=scoreMu.tolist(),base1X2=base.tolist(),pActivo=frozen['V2_cal']['probabilidad'],
     n=[len(y) for y in samples],media=means,multiplicador=float(scale[0]),
     ejemploMarcador=(scoreMu*scale).tolist(),ejemplo1X2=(base*scale).tolist(),ejemploP=scenario,
     diferenciaPP=[100*(x-y) for x,y in zip(scenario,frozen['V2_cal']['probabilidad'])],cobertura=high)
    return summary,sorted(players,key=lambda x:(x['equipo'],x['probable']!='Sí',-x['titular'],x['jugador'])),detail
    
def report_prices():
    with r.lock(r.REG):rows=r.records()
    by=pol.index(rows);out=[]
    for k,b in r.wide(rows).items():
        if b['inicio'][:10]!='2026-12-26':continue
        last=pol.last(b,by[k]);dk=last.get('draftkings',{});bet=last.get('bet365',{})
        lg,day,w,h,a=b['partido']
        out.append(dict(inicio_UTC=b['inicio'],liga=lg,local=h,visitante=a,casas=len(last),
              hora_bet365_UTC=bet.get('hora'),**{'bet365_'+s:y for s,y in zip('1X2',bet.get('cuotas',[None]*3))},
              observado_DraftKings_UTC=dk.get('hora'),**{'DraftKings_'+s:y for s,y in zip('1X2',dk.get('cuotas',[None]*3))}))
    return sorted(out,key=lambda x:x['inicio_UTC'])
def main():
    summary,players,detail=demo()
    dest=r.HERE/'resultados'/'previa_26'
    dest.mkdir(parents=True,exist_ok=True)
    for name,items in [('plantillas',players),('contraste_xg',detail),('cuotas_26',report_prices())]:
        with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
    (dest/'ejemplo.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print(summary)
    print([x for x in players if x['jugador'] in ('Alysson','Emiliano Buendía')])
if __name__=='__main__':main()
