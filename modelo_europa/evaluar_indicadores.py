"""Auditoría reproducible de conteos exactos. No consume datos de casas de apuestas."""
import collections
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import actual as a
from tools import admin_lab as lab
from modelo_europa.indicadores import rank_events,observed
from duelo import summary

PROFILES={'Ajustado':'','Estilo y once':'estilo','Duelo':'duelo','Original':'base','Ajustado + copas':'copas'}
def main(path=None):
    path=path or a.OUT
    root=a.OUT.parent/('comparativa_'+a.SEASON)
    root.mkdir(exist_ok=True,parents=True)
    stamp=path.stat().st_mtime_ns
    data,_,_=lab.archive(path,stamp)
    out=[]
    reports={}
    for label,variant in PROFILES.items():
        if not any(g.get(variant) for g in data['games']) and variant:continue
        acc=0
        first=0
        error=0
        freq=0
        n=0
        use=collections.Counter()
        future=collections.Counter()
        choices=collections.Counter()
        for g in data['games']:
            if not g.get('real') and variant!='copas':continue
            if not(g.get('base') and g.get('estilo') and g.get('duelo')):continue
            est=g[variant] if variant else g
            sim=lab.scenarios(path,stamp,est['key'])
            events=rank_events(sim)
            assert len(events)==3 and len({e['stat'] for e in events})==3
            if variant=='copas':
                for entry in est['marcadores']+est['alternativas']:
                    assert sim[entry['escenario']-1,:,0].tolist()==[entry['local'],entry['visita']]
            for pos,e in enumerate(events,1):
                kind=['Goles','Remates','Al arco','Córners','Faltas'][e['stat']]
                side=[g['local'],g['visita'],'Total'][e['side']]
                if not g.get('real'):
                    future[kind]+=1
                    choices[(kind,e['option'])]+=1
                    continue
                val=observed(g['real'],e)
                ok=int(val==e['option'])
                use[kind]+=1
                n+=1
                freq+=e['hits']/e['n']
                acc+=ok
                first+=ok*(pos==1)
                error+=abs(val-e['option'])
                out.append([g['fecha'],g['liga'],g['local'],g['visita'],label,pos,kind,side,e['option'],
                        round(e['hits']/e['n'],5),val,ok])
        stats=summary(data['games'],variant)
        stats.update(cantidades=acc,total=n,primero=first,mae=round(error/max(1,n),4),
                     probabilidadMedia=round(freq/max(1,n),5),evaluadas=use,programadas=future,opciones=len(choices))
        reports[label]=stats
        print(label,stats,flush=True)
    with open(root/'conteos_copas.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Fecha','Liga','Local','Visita','Modelo','Posición','Estadística','Equipo o total',
                    'Cantidad prevista','Proporción simulada','Cantidad real','Acierto'])
        w.writerows(out)
    (root/'conteos_copas.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    main(a.OUT.with_name('copas_'+a.SEASON+'.json') if '--candidato' in sys.argv else a.OUT)
