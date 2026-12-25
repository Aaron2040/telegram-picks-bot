"""Diagnóstico posterior a la selección. Mantiene fijos todos los pronósticos."""
from perfiles import OUT, table, read, save, csv, np, frozen
def checks():
    scored=read(OUT/'comparacion.json')
    predictions=read(OUT/'pronosticos.json')
    def key(r):return tuple(r[k] for k in ('fecha','liga','local','visita'))
    profiles={key(r):r for r in predictions}
    with (OUT/'por_partido.csv').open(encoding='utf-8-sig') as f:
        cases=list(csv.DictReader(f,delimiter=';'))
    cases_by_group={}
    lg=[]
    for sample,obj in scored.items():
        ref=obj['referencia']
        rows=[r for r in cases if obj['inicio']<=r['fecha']<=obj['fin'] and r[ref]]
        assert len(rows)==obj['n']
        leagues=sorted({r['liga'] for r in rows})
        days=sorted({r['fecha'] for r in rows})
        def covered(r):
            return all(min(person[var] for var in ('definicion_xg','definicion_puerta','posesion','portero_partidos'))>=5
                  for person in profiles[key(r)]['historial'])
        dense=[r for r in rows if covered(r)]
        def correct(row,k):
            calls=row[k].split(' / ')
            assert len(set(calls))==3
            result=int(row['final'] in calls)
            assert result==int(row['acierto '+k])
            return result
        def count(ss,k):return sum(correct(r,k) for r in ss)
        def change(ss,k):return count(ss,k)-count(ss,ref)
        scope={}
        for model in ('Combinada','Completa','V2'):
            wins=0;ties=0
            assert count(rows,model)==obj['modelos'][model]['aciertos'][1]
            assert count(rows,ref)==obj['modelos'][ref]['aciertos'][1]
            for league in leagues:
                subset=[r for r in rows if r['liga']==league]
                diff=change(subset,model)
                wins+=int(diff>0);ties+=int(diff==0)
                lg.append(dict(muestra=sample,liga=league,modelo=model,referencia=ref,n=len(subset),
                    aciertos=count(subset,model),aciertos_referencia=count(subset,ref),cambio=diff))
            def leave_out(field,groups):
                scores=[]
                for value in groups:
                    rem=[r for r in rows if r[field]!=value]
                    scores.append(100*change(rem,model)/len(rem))
                return dict(minimo=min(scores),maximo=max(scores),positivos=sum(x>0 for x in scores),n=len(scores))
            scope[model]=dict(ligas_gana=wins,ligas_empata=ties,ligas_pierde=len(leagues)-wins-ties,
                              sin_una_liga=leave_out('liga',leagues),sin_una_fecha=leave_out('fecha',days),
                              historial_cinco=dict(n=len(dense),aciertos=count(dense,model),referencia=count(dense,ref)))
        cases_by_group[sample]=scope
        print(sample,scope['Combinada'],scope['Completa']['historial_cinco'])
    save('estabilidad.json',cases_by_group)
    table('diagnostico_ligas.csv',lg)
    assert frozen()==read(OUT/'integridad.json')
if __name__=='__main__':checks()
