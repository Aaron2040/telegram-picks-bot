from pathlib import Path
import csv,json
from collections import Counter
HERE=Path(__file__).resolve().parent
OUT=HERE/'resultados'
def read(path):return json.loads((OUT/path).read_bytes())
def pct(n):return ('%.2f'% (n*100)).replace('.',',')+' %'
def number(n):return ('%.2f'%n).replace('.',',')
def write_summary():
    panel=read('panel.json')
    metrics=read('comparacion.json')
    r=metrics['Desde J2']
    groups=panel['comparacion']
    with (OUT/'reemplazos.csv').open(encoding='utf-8-sig') as f:
        records=list(csv.DictReader(f,delimiter=';'))
    lines=['# LuckyGuy | Evaluación de la V2 con bajas nominales y posesión','',
           'Temporada 2026/27, corte del 22 de diciembre. Evaluación retrospectiva. Se comparan los mismos encuentros de cada muestra. El Híbrido habitual sigue seleccionado al entrar en la [Mini App privada](https://t.me/Sir_LuckyBot?startapp=modelo).','',
           '**La V2 acertó 368 de los 1.320 marcadores entre sus tres primeras propuestas.** El Híbrido J2 acertó 353. La ventaja de 1,14 puntos queda dentro de la incertidumbre de la muestra. Para superar el 50 % habrían hecho falta 661 aciertos, 293 más. La masa media que la V2 asignó a esas tres opciones fue del 30,13 %. La cantidad de simulaciones por sí sola no aporta información nueva sobre el partido.','',
           '## Comparación por periodo','',
           '| Muestra | Perfil | Marcador principal | Tres marcadores | 1X2 | Pérdida logarítmica del marcador | RPS de 1X2 |','|---|---|---:|---:|---:|---:|---:|']
    for label in ['Desde J2','Diciembre','Híbrido habitual']:
        m=groups[label]
        for name,sub in m['modelos'].items():
            d=metrics[label]['modelos'][name]['metricas']
            cells=[label,name,*[f'{pct(h/m["n"])} ({h}/{m["n"]})' for h in sub],*['%.4f'%d[k] for k in ['log_marcador','RPS']]]
            lines.append('| '+' | '.join(cells)+' |')
    lines+=['','El 1X2 mide ganador local, empate o ganador visitante. Una pérdida y un RPS menores indican mejores probabilidades. Los 92 partidos del Híbrido habitual forman parte de los 251 de diciembre y de los 1.320 del curso. No se deben sumar. El Híbrido J2 usa la reconstrucción por jornada, también para esos 92 partidos. La referencia habitual solo cuenta con 92 pronósticos completos.','',
            '### Diferencia en puntos porcentuales de V2 frente a la referencia','',
            'Intervalos del 95 % por remuestreo de fechas completas, conservando los dos pronósticos de cada partido juntos.']
    for label,m in groups.items():
        d,a,b=m['diferencia']
        lines.append(f'- {label} ({m["n"]} partidos) cambia {number(d*100)} puntos, con intervalo de {number(a*100)} a {number(b*100)} puntos.')
    lines+=['','## Diez estadísticas desde la jornada 2','','Cada porcentaje mide la cantidad exacta por equipo después de redondear, sobre 2.640 observaciones. El error absoluto medio se calcula sobre la media prevista antes de redondear.','',
            '| Estadística | Híbrido J2 | V2 | Error Híbrido J2 | Error V2 |','|---|---:|---:|---:|---:|']
    a,b=[r['modelos'][k]['por_equipo'] for k in ('Híbrido J2','V2')]
    for k in a:lines.append('| '+' | '.join([k,pct(a[k]['acierto']),pct(b[k]['acierto']),number(a[k]['mae']),number(b[k]['mae'])])+' |')
    lines+=['','Las expulsiones tienen una frecuencia alta de ceros. Ese acierto aislado no mide la capacidad para detectar una tarjeta roja.','','## Posesión y saques de banda','',
           'La posesión anterior, ajustada por la del rival, alimenta el modelo de goles. La posesión del partido objetivo solo se usa al evaluar. Los saques se estiman en un modelo aparte con datos previos de varias ligas y una muestra mínima de 20 partidos. Ambas predicciones auxiliares se comparten en los dos perfiles, de modo que no ofrecen una ventaja comparativa atribuible al Híbrido o a la V2.','','| Dato | Registros reales | Pronósticos | Evaluables | Error medio por equipo |','|---|---:|---:|---:|---:|']
    for k,name,u in [('posesion','Posesión','puntos porcentuales'),('bandas','Saques de banda','saques')]:
        d=panel['extrasCoverage'][k];value=panel['extraStats']['Desde J2'][k]
        lines.append(f'| {name} | {d["reales"]}/1410 | {d["previos"]}/1440 | {value["n"]} | {number(value["mae"])} {u} |')
    lines+=['','Los 92 resultados del comparador reciente y los 120 programados tienen estos dos indicadores. Los partidos antiguos sin conteo real de saques se dejan sin dato. Los valores reconstruidos usan partidos jugados antes de la fecha y jornadas anteriores de la misma competición. La fecha de publicación inicial de cada estadística histórica no siempre está documentada.','','## Qué sabemos de las bajas','',
           'Se identificaron 1.608 registros de jugador y partido, 1.421 por lesión y 187 por sanción, en 454 encuentros finalizados. Una misma baja puede aparecer varias jornadas. En 18 ocasiones el jugador señalado acabó siendo titular. Se conserva ese error tal como aparecía antes del encuentro. De 421 bajas que afectaban al once previsto hubo 382 propuestas de relevo. En 226 casos el candidato fue titular (59,16 %). Es una comprobación de titularidad y no demuestra una sustitución táctica directa.','',
           '| Liga | Registros | Relevos propuestos | Titulares entre los relevos |','|---|---:|---:|---:|']
    for league in sorted(set(r['liga'] for r in records)):
        ls=[z for z in records if z['liga']==league]
        lines.append(f'| {league} | {len(ls)} | {sum(bool(z["relevo"]) for z in ls)} | {sum(z["entra_de_inicio"]=="True" for z in ls)} |')
    lines+=['','El programa busca coincidencias inequívocas entre los nombres publicados y los futbolistas que habían jugado en el club. Excluye a los afectados del once y prioriza candidatos con titularidades recientes en la misma línea. El código SUB se considera una entrada como suplente, sin asignarle posición. Si no hay candidato, se indica que el relevo está por confirmar. Solo se utilizan partes anteriores al partido, con un máximo de diez días y respetando la jornada indicada. En Bélgica, Dinamarca, Francia y Turquía falta una serie nominal utilizable.','',
           '## Entrenamiento y límites','',
           'El entrenamiento de diciembre usa 10.752 partidos previos al 1 de diciembre. La validación abarca 4.297 encuentros anteriores por bloques temporales. La temporada ya se había explorado, por lo que conviene confirmar los resultados con partidos nuevos. La capa de variables individuales solo tiene cobertura parcial. La V2 selecciona por pérdida logarítmica entre 216 combinaciones de regularización, mezcla con la presión ofensiva, intensidad relativa y volumen de goles. El corte de diciembre asignó 30 % al modelo ampliado y 70 % al de presión.','',
           '| Variante | Aciertos top 3 desde J2 | 1X2 |','|---|---:|---:|']
    for code,name in [('P','Presión'),('XI','V2 anterior'),('NOM','Once ajustado por bajas nominales'),('SIN','Con posesión, antes de regularizar'),('V2','V2 publicada')]:
        v=r['modelos'][code]['aciertos']
        lines.append(f'| {name} | {v[1]}/1320 | {v[2]}/1320 |')
    lines+=['','La mejora observada depende del ajuste conjunto. Por sí sola, la inclusión de la posesión no elevó el top 3. Una segunda prueba de 85 configuraciones distintas corrigió las frecuencias de marcadores y la relación entre goles bajos. La variante seleccionada por mes acertó 364 de 1.320. Se conserva como experimento aparte.','','## Fuentes de consulta','',
          '- [Open Matchday](https://github.com/oladeeayo/open-matchday/blob/master/DATA_DICTIONARY.md) para resultados, posesión y actuaciones.',
          '- [PL Catalogue](https://github.com/oladeeayo/pl-catalogue), [Fantasy Eredivisie](https://github.com/TopMarx/eredivisie) y [Fantasy Liga Portugal](https://github.com/TopMarx/ligaportugal) para las revisiones históricas de disponibilidad.',
          '- [Premier League](https://www.premierleague.com/en/news/4425344/which-players-are-suspended-or-close-to-a-ban-in-fantasy), [Bundesliga](https://www.bundesliga.com/de/bundesliga/news/voraussichtliche-aufstellungen-14-spieltag-ausfalle-verletzungen-sperren-40460), [Cadena SER](https://cadenaser.com/nacional/2026/12/14/laliga-fantasy-jugadores-sancionados-y-lesionados-para-la-jornada-17-y-posibles-sustitutos-cadena-ser/) y [Player Manager](https://www.playermanager.info/2026/12/18/fantacalcio-guida-alla-formazione-tutti-gli-assenti-della-16-giornata/) para partes por jornada y sanciones. Las fuentes editoriales pueden contener errores. La URL de cada parte se conserva en la auditoría.',
          '- [Sports Data Vault](https://sportsdatavault.com/en/data/) para las muestras gratuitas semanales, más [40 fichas públicas con su enlace](../actas_banda.json). Las páginas del proveedor completo pueden requerir un plan de pago. Uso de investigación privada, sin contratación ni redistribución de las tablas originales.','',
          '## Archivos','',
          '[Resultados por liga](por_liga.csv) | [Marcadores por partido](partidos.csv) | [Estadísticas](resumen_estadisticas.csv) | [Bajas y relevos](reemplazos.csv) | [Posesión y saques](posesion_y_saques.csv)','',
          'Para reproducir este corte desde paso7, con los datos locales conservados, ejecuta en este orden los siguientes comandos.','',
          '```powershell','python entrenar_siete.py','python regularizar.py','python frecuencias_siete.py','python test_siete.py','python resumen_siete.py','```','',
          'La Mini App muestra este corte de V2. Las nuevas jornadas requieren actualizar las fuentes y producir un nuevo corte.']
    (OUT/'informe.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':write_summary()
