"""Reproduce V2, verifica la paridad de la copia y exporta coeficientes experimentales."""
from entrenar_v2 import *
from modelo_europa.v2 import goles_zip as z

def main():
    ms,gs,n,p,rows,h=data()
    f=nv.read(OUT/'modelo.json')
    for k,sha in f['fuentes'].items():
        assert hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==sha
    for r in f['seleccion']:
        assert r['ultimo'] is None or r['ultimo']<r['corte']
        assert r['anteriores']==sum(m.day<r['corte'] for m in gs[:n])
    snap=nv.read(ROOT/'modelo_europa/salida/temporada_2627.json')
    live={g['key']:g for g in snap['games']+snap['historial'] if g.get('real') and g['jornada']>=2}
    assert len(live)==n
    for m in gs[:n]:
        assert all(live[m.panel['key']][k]==m.panel[k] for k in ['fecha','liga','jornada','local','visita','real','movil'])
    prev=nv.read(OUT/'programados.json')
    past=nv.read(OUT/'retrospectivo.json')
    stat=nv.read(OUT/'v2_estadisticas_programados.json')
    assert not set(prev)&set(past)
    assert len(past)==n and set(prev)==set(stat) and len(prev)==120
    for source in [past,prev,stat]:
        for r in source.values():
            a=np.array(r['estimacion'])
            assert a.shape==(2,10) and np.allclose(a,reconcile(a))
            assert abs(sum(r['probabilidad'])-1)<1e-10 and min(r['probabilidad'])>0
            top=r['marcadores']
            assert len(set((t['local'],t['visita']) for t in top))==5
            assert all(l['probabilidad']>=r['probabilidad'] for l,r in zip(top,top[1:]))
    for k,v in stat.items():
        assert v['marcadores']==p['juegos'][k]['marcadores'] and v['probabilidad']==p['juegos'][k]['probabilidad']
    engine=Modelo(ms,2026)
    cfg=f['seleccion'][-1]['parametros']
    capture={}
    # Solo cambia constantes dentro de esta ejecución y las restaura al terminar.
    ori=z.MEDIA_VIDA,z.RIDGE,z.PESO_REMATES
    try:
        z.MEDIA_VIDA,z.RIDGE,z.PESO_REMATES,w=cfg
        for i in range(n,len(gs)):
            m=gs[i]
            cut=min(m.day,FREEZE);o=dt.date.fromisoformat(cut).toordinal()
            key=' / '.join((m.league,cut,'J'+str(m.week)))
            if key not in capture:
                ix,b=engine.ajustar(m.league,o,m.week)
                capture[key]=dict(liga=m.league,corte=cut,jornada=m.week,intercepto=b[0],localia=b[1],
                    coeficientes={club:dict(ataque=b[2+j],concesion=b[2+j+len(ix)]) for club,j in ix.items()})
            ref=engine.predict(m,cut)**w*np.maximum(.05,np.array(h[i]['estimacion'])[:,0])**(1-w)
            assert np.allclose(ref,np.array(prev[m.panel['key']]['estimacion'])[:,0],rtol=0,atol=1e-10)
    finally:z.MEDIA_VIDA,z.RIDGE,z.PESO_REMATES=ori
    dump('coeficientes.json',dict(parametros=cfg,grupos=capture))
    reliability=[]
    for j,source in enumerate((h[:n],rows[:n])):
        mass=np.array([[c['veces']/s['size'] if j==0 else c['probabilidad'] for c in s['marcadores'][:3]] for s in source])
        obs=np.array([[(t['local'],t['visita'])==m.score for t in s['marcadores'][:3]] for m,s in zip(gs[:n],source)])
        top3=mass.sum(1)
        assert np.all((top3>0)&(top3<=1))
        bins=[]
        for low,up in [(0,.25),(.25,.30),(.30,.35),(.35,1.01)]:
            ix=(top3>=low)&(top3<up)
            bins.append([int(ix.sum()),top3[ix].mean(),obs[ix].sum(1).mean()] if ix.any() else [0,None,None])
        reliability.append(dict(media1=mass[:,0].mean(),media3=top3.mean(),bins=bins))
    dump('confianza.json',reliability)
    print('OK',n,'partidos comunes',len(capture),'grupos de parámetros,',len(prev),'pendientes y',len(past),'retrospectivos.')
    print(reliability[1])
if __name__=='__main__':main()
