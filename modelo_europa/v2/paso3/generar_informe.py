"""Informe de investigación autónomo. Solo lee los resultados de esta carpeta."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'resultados'

def build():
    with (OUT/'por_partido.csv').open(encoding='utf-8-sig') as fp:
        rows=list(csv.DictReader(fp,delimiter=';'))
    summary=json.loads((OUT/'comparacion.json').read_bytes())
    keys=['fecha','liga','jornada','local','visita','final','historial_reciente',
          'V2 + xG','V2 + remates a puerta','V2 base','Híbrido','Híbrido J2']
    payload={'scores':summary,'games':[{k:r[k] for k in keys} for r in rows]}
    html=(ROOT/'plantilla.html').read_text(encoding='utf8')
    (OUT/'informe.html').write_text(html.replace('__DATA__',json.dumps(payload,
       ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')),encoding='utf8')

if __name__=='__main__':build()
