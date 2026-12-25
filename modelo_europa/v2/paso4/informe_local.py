"""Informe sin red, separado del bot."""
from pathlib import Path
import json,csv
HERE=Path(__file__).resolve().parent
OUT=HERE/'resultados'
def build():
    names=('fecha','local','visita','liga','jornada','final','Híbrido','Híbrido J2','V2','Completa','Combinada')
    with (OUT/'por_partido.csv').open(encoding='utf-8-sig') as fp:
        games=[{k:r[k] for k in names} for r in csv.DictReader(fp,delimiter=';')]
    data={'samples':json.loads((OUT/'comparacion.json').read_bytes()),
          'stability':json.loads((OUT/'estabilidad.json').read_bytes()),'games':games}
    txt=(HERE/'plantilla.html').read_text(encoding='utf8')
    (OUT/'informe.html').write_text(txt.replace('__DATA__',json.dumps(data,ensure_ascii=False,
                    separators=(',',':'),allow_nan=False).replace('<',r'\u003c')),encoding='utf8')
if __name__=='__main__':build()
