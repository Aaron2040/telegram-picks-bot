"""Comprueba el paquete y prepara una muestra local sin sesión de Telegram."""
from pathlib import Path
import sys,json
import numpy as np
from combinar import SOURCE,load,OUT,PREV,identity
ROOT=PREV.parents[2]
sys.path.insert(0,str(ROOT))
from tools import admin_lab,lab_v2
from modelo_europa import principales

def check():
    published=load(lab_v2.FILE)
    old=load(SOURCE)
    assert lab_v2.FILE==OUT/'panel.json'
    panel=published['juegos'];baseline=old['juegos']
    assert set(panel)==set(baseline)
    assert published['extras']==old['extras']
    a=np.load(PREV/'resultados/modelos.npz')
    prob={tuple([k,f,int(j),*teams]):(pr,y) for k,f,j,teams,pr,y in zip(a['liga'],a['fecha'],a['jornada'],a['equipos'],a['V2_uefa_prob'],a['real'])}
    hits3=signo=finished=0
    for key,r in panel.items():
        orig=baseline[key]
        assert {**r,'probabilidad':orig['probabilidad']}==orig
        assert len(r['marcadores'])==5
        p=r['probabilidad']
        assert abs(sum(p)-1)<1.e-9 and 0<min(p) and max(p)<1
        markets=principales.rank([],p)
        for mk in markets:
            assert mk['prob']==p[mk['side']]+(p[1] if mk['stat']=='doble' else 0)
        if identity(r) in prob:
            ref,goals=prob.pop(identity(r))
            assert np.array_equal(p,ref)
            finished+=1
            hits3+=int(any([s['local'],s['visita']]==goals.tolist() for s in r['marcadores'][:3]))
            signo+=int(np.argmax(p)==1+int(np.sign(goals[1]-goals[0])))
        else:assert r['fecha']>published['hasta']
    assert not prob and (finished,hits3,signo)==(1320,370,727)
    assert len(panel)-finished==120
    print('Probabilidades, mercados, escenas y planteles originales',len(panel),hits3,signo,flush=True)

def mock():
    admin_lab.auto_update=False
    path=admin_lab.snapshot()
    stamp=(path.stat().st_mtime_ns,lab_v2.stamp())
    overview,lookup,players=admin_lab.archive(path,stamp)
    sample=load(ROOT/'tmp/prueba_local_v210.json')
    assert overview['v2Info']['partidos']==1440
    assert overview['v2Info']['comparacion']['Desde J2']['modelos']['V2']==[125,370,727]
    merged=0
    for game in lookup.values():
        if 'v2' not in game:continue
        row=game['v2'];merged+=1
        assert row['combinada'] and row['hasta']<game['fecha']
        assert lookup[row['key']] is row
        assert all(s['escenario'] for s in row['marcadores'])
    assert merged==1440
    sample['datos']['v2Info']=overview['v2Info']
    for k,item in sample.items():
        if k=='datos':fixtures=item['games']
        elif k.startswith('partido/'):fixtures=[item]
        else:continue
        for g in fixtures:
            if 'v2' in g:
                found=next(h for h in lookup.values() if 'v2' in h and identity(h)==identity(g))
                g['v2']=found['v2']
    for k in list(sample):
        if k.startswith('jugadores/v'):
            row=lookup[k.split('/')[1]]
            sample[k]['markets']=principales.markets(row,sample[k]['totals'],sim=admin_lab.scenarios(path,stamp,row['key']))
    (ROOT/'tmp/combinada16/sample.json').write_text(json.dumps(sample,ensure_ascii=False),encoding='utf8')
    print('Verificado en el servidor local',merged,flush=True)
if __name__=='__main__':
    check()
    mock()
