import math
from selector import *
PRIV=P
from datos_fc import r
verify()
src=HERE.parent/'mercado_2627/privado/corte.json'
archive=read((HERE.parents[3]/read(src)['dir'])/'temporada_2627.json')
lookup={r.gid(g):[g['local'],g['visita']] for g in archive['games']+archive['historial'] if g.get('real')}
matches=read(PRIV/'comparacion.json')
for g in matches:
    g['clubs']=lookup[g.pop('id')]
    a,b=g['v2']['estimacion']
    g['perfil']=[f'{t:.2f}'.replace('.',',') for t in (a[0],b[0],a[1]+b[1],a[3]+b[3],abs(a[10]-b[10]))]
    for k in ['v2','cronologico']:
        g[k]['estimacion']=[[None if x is None else math.floor(x+.5) for x in row] for row in g[k]['estimacion']]
matches.sort(key=lambda m:(m['fecha'],m['liga']),reverse=True)
report=read(HERE/'resultados.json')
payload=json.dumps(dict(data=report,games=matches),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
html=(HERE/'plantilla.html').read_text(encoding='utf8').replace('__COLECCION__',payload)
(HERE/'Comparacion.html').write_text(html,encoding='utf8')
print('Archivo local',len(html),'caracteres')
