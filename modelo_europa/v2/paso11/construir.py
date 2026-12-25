"""Publica solo la vista previa local, sin conexiones salientes."""
from europa import *
import re
def build():
    lab=HERE.parents[2]/'webapp/lab/index.html'
    brand=re.search(r'<strong class="wordmark".*?</strong>',lab.read_text(encoding='utf8'),re.S).group()
    pg=(HERE/'plantilla.html').read_text(encoding='utf8')
    eu=read(OUT/'torneos.json')
    games=read(OUT/'partidos_liga.json')
    legacy=read(OUT/'liga_predicciones.json')
    for a,b in zip(games,legacy,strict=True):
        assert a['fecha']==b['fecha'] and a['liga']==b['liga']
        a['original']=b['top_original']
    info=dict(report=read(OUT/'ajuste_final.json')['comparacion'],games=games,cup=eu['copas'],euro=eu['metricas'],fields=eu['campos'],titles=TITLES)
    pg=pg.replace('__BRAND__',brand).replace('__DATA__',json.dumps(info,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    (HERE/'LuckyGuy_Europa.html').write_text(pg,encoding='utf8')
    print('Vista previa',len(pg))
if __name__=='__main__':build()
