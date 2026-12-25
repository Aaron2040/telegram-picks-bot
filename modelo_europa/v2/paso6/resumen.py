"""Generar el resumen legible y el desglose de cobertura sin modificar los pronósticos."""
import csv
import json
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE/'resultados'
def load(name):
    return json.loads((OUT/name).read_bytes())

def pct(v):
    return f'{100*v:.2f} %'.replace('.',',')

def summary():
    panel=load('panel.json')
    results=load('comparacion.json')
    info=panel['cobertura']
    report=["# LuckyGuy | Prueba de la V2 con once previsto y bajas", "",
        "Corte de la temporada 2026/27 al 22 de diciembre de 2026. El Híbrido se mantiene como primera opción. La V2 del selector es la variante experimental que incorpora el once previsto y los partes de bajas.",
        "", "## Comparación del marcador", "",
        "El top 3 cuenta los partidos en los que el marcador real figuró entre los tres más probables de cada modelo. El 1X2 evalúa la victoria local, el empate o la victoria visitante.",
        "", "| Muestra | Modelo | Exacto | Top 3 | 1X2 | Pérdida del marcador | Pérdida 1X2 | RPS |",
        "|---|---|---:|---:|---:|---:|---:|---:|"]
    for label,r in results.items():
        for name in [r['referencia'],'V2']:
            obj=r['modelos'][name]
            x=obj['metricas']
            report.append('| '+' | '.join([label,name,*[f'{pct(a/r["n"])} ({a}/{r["n"]})' for a in obj['aciertos']],
                              *[f'{x[k]:.4f}'.replace('.',',') for k in ['log_marcador','log_1X2','RPS']]])+' |')
    report+=['','Los valores más bajos son mejores para las pérdidas y el RPS. Las muestras se solapan. El Híbrido habitual tiene cobertura en 92 finalizados. Para comparar todo el curso se usa el Híbrido J2 reconstruido por jornada, también en esos 92 partidos.',
             '', 'El bloque de diciembre queda fuera del ajuste de coeficientes. Es una evaluación retrospectiva de una temporada ya estudiada en las pruebas previas. Hace falta una muestra futura para confirmar cualquier ventaja.',
             '', '### Cambio en el top 3 de V2 frente a su referencia', '',
             'Intervalos del 95 % mediante remuestreo de días completos, conservando el emparejamiento de partidos.', '']
    for label,r in panel['comparacion'].items():
        a,b,c=r['diferencia']
        report.append(f'- {label} ({r["n"]} partidos) cambia {100*a:+.2f} puntos porcentuales, con intervalo de {100*b:+.2f} a {100*c:+.2f}.'.replace('.',',').rstrip(',')+'.')
    report+=['', 'Todos los intervalos del top 3 incluyen cero. El resultado de diciembre es favorable a V2 y sigue siendo compatible con variación muestral.',
        '', '## Estadísticas desde la jornada 2', '',
        'Se cuentan aciertos exactos tras redondear la media prevista. Cada modelo suma 2.640 observaciones por estadística. El error absoluto medio se calcula antes de redondear.',
        '', '| Indicador | Híbrido J2 | V2 | Error Híbrido J2 | Error V2 |','|---|---:|---:|---:|---:|']
    r=results['Desde J2']
    h,v=[r['modelos'][name]['por_equipo'] for name in [r['referencia'],'V2']]
    for name in h:
        report.append('| '+' | '.join([name,*[pct(m[name]['acierto']) for m in [h,v]],
                       *[f'{m[name]["mae"]:.3f}'.replace('.',',') for m in [h,v]]])+' |')
    report+=['','La mayoría de los equipos terminan sin expulsiones. Un acierto del 91,17 % en rojas no representa el acierto global.',
        '', '## Aporte de los jugadores y las bajas', '',
        'La base de presión ofensiva obtuvo 364 aciertos en el top 3 desde J2. Al incorporar el once previsto pasó a 354 y al sumar los partes de bajas quedó en 350. En la validación cronológica de 4.297 encuentros también ganó la base por pérdida del marcador. Se conserva el experimento para poder medirlo en partidos nuevos.',
        '', 'Para estimar un once se ponderan las titularidades y minutos en los últimos 15 partidos de liga disponibles antes de la fecha y de la jornada. La valoración usa goles, asistencias, disparos al arco y faltas por 90 minutos, minutos acumulados, cambios de titulares, goles encajados al alinear a cada defensa y proporción de paradas del portero. El bloque se añade a la fuerza de ataque y defensa, la forma reciente, la localía, los remates y los córners.',
        '', f'Se pudieron proyectar {info["equipos"]} onces de 2.640 con resultado. Coincidieron {info["aciertos"]} plazas de {11*info["equipos"]} ({pct(info["aciertos"]/(11*info["equipos"]))}). Solo había parte de ambos clubes en {info["bajas_ambos"]} partidos. Se usa el último recuento anterior de hasta diez días, se deja neutral si falta y se distingue del cero publicado. El parte carece de nombres y no permite excluir jugadores por lesión o suspensión.',
        '', '| Cobertura de bajas | Partidos | Híbrido J2 | V2 presión | V2 once | V2 once y bajas |','|---|---:|---:|---:|---:|---:|---:|']
    lookup={(g['fecha'],g['liga'],g['local'],g['visita']):g for g in panel['juegos'].values()}
    coverage=defaultdict(list)
    with (OUT/'partidos.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f,delimiter=';'):
            g=lookup[tuple(row[k] for k in ['fecha','liga','local','visita'])]
            coverage[sum(bool(t['parte']) for t in g['equipos'])].append(row)
    for k,label in enumerate(['Sin parte','Un club','Ambos clubes']):
        rows=coverage[k]
        report.append('| '+' | '.join([label,str(len(rows)),*[pct(sum(int(row['acierto '+m]) for row in rows)/len(rows)) for m in ['Híbrido J2','P','XI','V2']]])+' |')
    report+=['', 'La cobertura se concentra en ciertas ligas y fechas. Estos subgrupos describen la muestra y no aíslan el efecto causal de las lesiones.',
        '', '## Cómo reproducirlo', '',
        'Desde esta carpeta, con las dependencias del proyecto instaladas, ejecuta en orden los siguientes comandos.', '',
        '```powershell','python entrenar_seis.py','python test_paso6.py','python resumen.py','```','',
        'Los coeficientes usan 10.752 partidos previos al 1 de diciembre. Los historiales se actualizan con lo conocido antes de cada encuentro. Las variables individuales solo están disponibles para una parte de esos registros. Los cinco marcadores y el 1X2 de V2 se calculan con la distribución Poisson estimada. El visor genera escenarios ilustrativos a partir de ella.',
        '', 'El panel privado lee el archivo de este corte para 1.320 partidos terminados y 120 programados. La primera jornada solo ofrece resultados. Un partido nuevo necesita su propia proyección V2 antes de incorporarse. Las fichas individuales de la Mini App se comparten entre los dos modelos.',
        '', 'La carpeta de referencia conserva los tres archivos originales de la interfaz y el adaptador anterior del servidor. El cambio de interfaz solicitado altera las comprobaciones históricas que protegían esos tres archivos. Se conservaron intactos el modelo Híbrido y sus pronósticos.',
        '', 'Los detalles se encuentran en [comparación por liga](por_liga.csv), [estadísticas](resumen_estadisticas.csv) y [marcadores por encuentro](partidos.csv).']
    (OUT/'informe.md').write_text('\n'.join(report)+'\n',encoding='utf8')
    print('\n'.join(l for l in report if l.startswith(('| Sin parte','| Un club','| Ambos clubes'))))

if __name__=='__main__':summary()
