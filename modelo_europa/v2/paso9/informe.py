"""Compara los mismos pronósticos reconstruidos con el modelo del paquete y con la V2 anterior."""
from pathlib import Path
import json
import csv
import numpy as np

folder=Path(__file__).parent/'resultados'
results=json.loads((folder/'comparacion.json').read_bytes())
with (folder/'partidos.csv').open(encoding='utf-8-sig') as f:
    games=list(csv.DictReader(f,delimiter=';'))
per_date={}
for g in games:
    entry=per_date.setdefault(g['fecha'],[0,0])
    entry[0]+=int(g['acierto V2'])-int(g['acierto ANT'])
    entry[1]+=1
counts=np.array(list(per_date.values()))
n=len(counts)
boot=np.random.default_rng(829).multinomial(n,np.full(n,1/n),10000) @ counts
lo,hi=np.quantile(100*boot[:,0]/boot[:,1],[.025,.975])
def number(n,digits=2):
    return f'{n:.{digits}f}'.replace('.',',')
lines=['# LuckyGuy | Entrenamiento de goles de la V2',
       '', 'Corte del 22 de diciembre de 2026. El Híbrido se mantiene como modelo principal. La V2 usa el ajuste del paquete adjunto para goles y conserva la estimación de las otras acciones y el análisis de plantillas del panel. Las paradas se reconcilian con los goles y los tiros a puerta del rival.',
       '', '## Lectura del cambio',
       '', f'En 1.320 partidos, el marcador final apareció 370 veces entre las tres primeras opciones de la nueva V2 y 368 veces con la versión anterior. La diferencia de 0,15 puntos tiene un intervalo del 95 % de {number(lo)} a {number(hi)} puntos al remuestrear fechas completas 10.000 veces. La muestra admite también un retroceso.',
       '', 'La nueva V2 acertó ocho resultados 1X2 más, pero once marcadores principales menos. Los errores probabilísticos subieron. El número de aciertos y la calidad de las probabilidades miden aspectos distintos. Para log loss y RPS, un valor menor es mejor.',
       '', 'Las cifras son reconstrucciones históricas. El archivo adjunto indica que sus pesos se eligieron con datos hasta octubre. La muestra de diciembre sirve como comprobación adicional y se solapa con la de toda la temporada. Ninguna de las tres muestras equivale a una evaluación futura.']
for name in ['Desde J2','Diciembre','Híbrido habitual']:
    data=results[name]
    lines+=['',f"## {name} ({data['n']} partidos)",'',f"Del {data['inicio']} al {data['fin']}.",'',
            '| Modelo | Marcador principal | Entre los tres | 1X2 | Log loss del marcador | Log loss 1X2 | RPS |',
            '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for key in [data['referencia'],'ANT','V2']:
        r=data['modelos'][key]
        title={'V2':'V2 con el ZIP','ANT':'V2 anterior'}.get(key,key)
        cols=[f"{v} ({number(100*v/data['n'])} %)" for v in r['aciertos']]
        cols.extend(number(r['metricas'][k],4) for k in ['log_marcador','log_1X2','RPS'])
        lines.append('| '+' | '.join([title]+cols)+' |')
lines+=['','## Método','',
        'El ajuste usa los históricos locales normalizados de tres temporadas anteriores y la temporada 2026/27. En cada corte se excluyen las fechas posteriores, la propia fecha y los partidos de la misma liga con jornada igual o mayor. Los remates proceden de los encuentros ya finalizados. La intensidad de gol combina un 75 % del ajuste del ZIP y un 25 % de la referencia Híbrido J2 en escala logarítmica.',
        '', 'Se conservaron las ponderaciones del ZIP y se adaptó su lectura de históricos al proyecto. El código aislado evita sobrescribir el Híbrido o cambiar claves de simulaciones y mantiene la aplicación con dos opciones. El informe se actualiza al ejecutar aplicar_zip.py y después informe.py desde esta carpeta.',
        '', '[Detalle por partido](partidos.csv) | [Por liga](por_liga.csv) | [Estadísticas](resumen_estadisticas.csv) | [Pronósticos programados del corte](futuros.json)']
(folder/'informe.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
print(number(lo),number(hi))