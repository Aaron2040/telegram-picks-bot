"""Libro independiente, de solo lectura y sin recalcular probabilidades."""
from . import registro as r, politica as pol, puntuacion as met
import json

def build(rows,final,exclude,rule,now):
    cases=[]
    caps=pol.index(rows)
    for k,b in r.wide(rows).items():
        if k in exclude:continue
        leg=pol.entry(b,caps[k],rule,True)
        if not leg:continue
        league,day,gw,h,a=b['partido']
        if k in final:
            leg=pol.settle(leg,met.outcome(final[k]),pol.last(b,caps[k]))
        status='Liquidado' if 'saldo' in leg else 'Previo' if r.parse(b['inicio'])>now else 'Esperando resultado'
        cases.append(dict(leg,liga=league,local=h,visita=a,estado=status))
    return dict(casa=rule['casa'],minimo=rule['suerte']['cuotaMinima'],utc=r.iso(now),
                resumen=met.account(cases),lista=sorted(cases,key=lambda x:x['inicio']))

def view():
    if not r.flags()['cuotas']:raise ValueError('Cuotas desactivadas')
    with r.lock(r.REG):
        lots=r.lotes()
        def current(name,default):
            return json.loads((lots[-1]/name).read_bytes()) if lots else default
        return build(r.records(),current('finales.json',{}),current('excluidos.json',[]),pol.policy(),r.now())
