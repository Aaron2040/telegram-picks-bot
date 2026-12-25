"""Informe autónomo de solo lectura. Reconstruible sin acceder a Telegram."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'resultados'


def build():
    def read(name):return json.loads((OUT/name).read_bytes())
    def key(g):return tuple(g[k] for k in ('fecha','liga','local','visita'))
    model=read('modelo.json')
    scores=read('evaluacion.json')
    fixtures=read('lineas.json')
    predictions={key(p):p for p in read('pronosticos.json')}
    for f in fixtures:
        f['pred']={k:predictions[key(f)][k] for k in ('estimacion','marcadores','probabilidad')}
    content=json.dumps(dict(scores=scores,games=fixtures),allow_nan=False,ensure_ascii=False,separators=(',',':'))
    html=(ROOT/'plantilla.html').read_text(encoding='utf8').replace('__DATA__',content.replace('<',r'\u003c'))
    (OUT/'informe.html').write_text(html,encoding='utf8')
    print('Informe',len(html),len(fixtures),model['config'])


if __name__=='__main__':
    build()
