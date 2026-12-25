"""Panel local y autocontenido. No se conecta a Telegram."""
from entrenar import OUT, read, MET, PLAYER
from pathlib import Path
import json
doc = json.loads((OUT/'resultados.json').read_text(encoding='utf8'))
doc['control']=read('validacion_secuencial.csv')
doc['otros']=read('resultados_10_ligas.csv')
doc['individual']=read('prueba_jugadores.csv')
doc['variables']=MET
doc['pj']=PLAYER
template = (Path(__file__).with_name('panel.html')).read_text(encoding='utf8')
(OUT/'informe.html').write_text(template.replace('/*DATA*/',json.dumps(doc,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf8')
