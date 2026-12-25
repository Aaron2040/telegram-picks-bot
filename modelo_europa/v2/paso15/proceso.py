"""Ejecutar con python -m modelo_europa.v2.paso15.proceso [--cuotas] [--solo-registro]."""
from . import registro as r, cuotas, evaluar as ev, capas
import json, argparse, csv
from collections import Counter

def update(sync=False):
    cfg=r.flags()
    games,v=r.source()
    added=r.emit(games,v)
    if sync and cfg['cuotas']:cuotas.sync()
    if cfg['registro']:
        capas.save_cal()
        history=[(v[r.ident(g)],tuple(int(t[0]) for t in g['real'])) for g in games if g.get('real') and r.ident(g) in v]
        capas.save_goals(history,list(v.values()))
        if cfg['simulacion'] or cfg['top3']:capas.save_grid()
    with r.lock(r.REG):events=r.records()
    table=r.wide(events)
    for row in table.values():
        assert r.before(r.parse(row['emitido']),row['inicio'])
        for name in ('H','H_habitual','V2','V2_cal','V2_goles_ensayo','V2_matriz'):
            if name not in row:continue
            assert abs(sum(row[name]['probabilidad'])-1)<1e-8
            assert r.before(r.parse(row[name].get('emitido',row['emitido'])),row['inicio'])
    print('Emisiones nuevas',added,'columnas',Counter(o['tipo'] for o in events))
    ev.OUT.mkdir(exist_ok=True,parents=True)
    if cfg['cuotas']:
        paper=cuotas.evaluate(events,games)
        ev.save('papel.csv',[dict(modelo=model,**metrics) for model,metrics in paper.items()])
        prices=[e for e in events if e['tipo']=='captura']
        print('Con cuotas',len({q['id'] for q in prices}),'finalizados comparables',paper['V2']['n'])
    return table

def run(sync=False,only=False):
    cfg=r.flags()
    if not only:
        rows=ev.pair()
        a,b=ev.temperature(rows)
        if cfg['calibrar']:assert b[0]<a[0] and b[1]<a[1]
        ok_goals=ev.test_goals(rows)
        ok_top=ev.table(rows)
        assert ok_goals or not cfg['goles']
        assert ok_top or not cfg['top3']
        ev.final(rows,cfg)
    update(sync)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cuotas',action='store_true')
    p.add_argument('--solo-registro',action='store_true')
    args=p.parse_args()
    run(args.cuotas,args.solo_registro)
