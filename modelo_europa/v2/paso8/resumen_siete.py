"""Genera el informe de cobertura del corte privado a partir de las salidas de V2."""
from pathlib import Path
from collections import Counter
import csv
import json

HERE = Path(__file__).resolve().parent
out = HERE/'resultados'
panel = json.loads((out/'panel.json').read_bytes())
with (out/'reemplazos.csv').open(encoding='utf-8-sig') as f:
    linked = list(csv.DictReader(f,delimiter=';'))
clubs = Counter(x['liga'] for x in linked)
notes = Counter(g['liga'] for g in panel['juegos'].values() for team in g['equipos']
                for item in team.get('soloParte',[]))
matches = Counter(g['liga'] for g in panel['extras'].values() if g['posesion']['real'])
throws = Counter(g['liga'] for g in panel['extras'].values() if g['bandas']['real'])
stats = panel['extraStats']['Desde J2']['bandas']
scores = panel['comparacion']['Desde J2']
lines = [
    '# LuckyGuy | Cobertura de la V2',
    '',
    f"Temporada 2026/27. Corte del {panel['hasta']}. Uso privado.",
    '',
    'Cada registro de baja corresponde a un jugador en un partido. Un jugador puede figurar en varias jornadas. Los partes sin vínculo con un historial del plantel se muestran aparte y no alteran el once previsto. Los posibles reemplazos son estimaciones.',
    '',
    '| Liga | Partidos finalizados | Con saques de banda | Bajas vinculadas | Solo en el parte |',
    '| --- | ---: | ---: | ---: | ---: |',
    *[f'| {k} | {matches[k]} | {throws[k]} | {clubs[k]} | {notes[k]} |' for k in sorted(matches)],
    f'| **Total** | {sum(matches.values())} | {sum(throws.values())} | {sum(clubs.values())} | {sum(notes.values())} |',
    '',
    f"En los {stats['n']} partidos con estimación previa y registro final, el error medio de los saques fue de {stats['mae']:.2f} por equipo.".replace('.',',',1),
    '',
    'La estimación de saques requiere al menos 24 partidos anteriores de varias ligas. Se descartan actas con marcador inconsistente, discrepancias y datos incompletos. Los registros de las primeras jornadas pueden aparecer únicamente en Resultado.',
    '',
    '## Predicciones principales',
    '',
    'Si una cantidad encabeza la selección inicial, las cantidades destacadas de ese partido se calculan con la cifra redondeada de la tabla. En un total se suma antes de redondear. Se conserva el sentido de la predicción y se incluye el propio valor. Si el candidato inicial cae por debajo del 70 %, la aplicación identifica su cifra como referencia. El porcentaje se calcula con la nueva cantidad. Cuando lidera una victoria, un empate o la doble oportunidad, se mantiene la selección original.',
    '',
    '### Aston Villa y Fulham',
    '',
    'La [previa de Fulham](https://www.fulhamfc.com/news/2026/october/30/matchday-preview-aston-villa/) informa de tres lesionados del Aston Villa y la sanción de Sessegnon. El [registro del encuentro](https://www.sportsdatavault.com/en/football/match/1793610) da 15 y 9 saques de banda. El pronóstico reconstruido de 34 o menos se calculó con 35 partidos anteriores. Se cumplió en 17 de los 35 escenarios empíricos, un 48,6 %.',
    '',
    '## Marcadores desde la jornada 2',
    '',
    f"El resultado final entró entre los tres primeros en {scores['modelos']['V2'][1]} de {scores['n']} para V2 y en {scores['modelos']['Híbrido J2'][1]} para el Híbrido J2. Es una reconstrucción histórica. No se observó una mejora del top 3 de V2 en este corte.",
    '',
    '[Actas individuales](../actas_banda.json) | [Muestras gratuitas](https://sportsdatavault.com/en/data/) | [Partes y relevos](reemplazos.csv) | [Posesión y saques](posesion_y_saques.csv)',
    '',
    'Para reproducir el corte desde paso8 con los datos locales, ejecutar en orden.',
    '',
    '```powershell',
    'python entrenar_siete.py',
    'python regularizar.py',
    'python frecuencias_siete.py',
    'python test_ocho.py',
    'python resumen_siete.py',
    '```',
]
(out/'informe.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
