"""Agrega el informe a partir del ensayo cerrado. No reentrena ni consulta la red."""
from pathlib import Path
from hashlib import sha256
import json

here=Path(__file__).resolve().parent
r=json.loads((here/'evaluacion.json').read_bytes())
names={'M2.5':'Más/menos 2,5','MAH':'Hándicap asiático','MAM':'Ambos marcan',
       'F1':'Concentración de remates','F2':'Cambio tras el descanso'}
def dec(x,d=2):
    return f'{x:.{d}f}'.replace('.',',')
def pair(m,d=5):
    return ' → '.join(dec(m[i],d) for i in ('base','ensayo'))
def hits(m):
    return ' → '.join(f"{m[a]} ({dec(100*m[b])} %)" for a,b in [('antes','base'),('despues','ensayo')])
def interval(m,acc=False,field='ic95'):
    factor=100 if acc else 1
    return '['+' a '.join(dec(t*factor,2 if acc else 6) for t in m[field])+']'
def table(cols,rows):
    return '\n'.join(['| '+' | '.join(map(str,x))+' |' for x in [cols,['---']+['---:']*(len(cols)-1),*rows]])
def overall(group):
    return table(['Señal añadida','Partidos','1X2','Top 1','Top 3'],[
        [names[k],v['n'],*[hits(v['metricas'][l]) for l in ['1X2','top1','top3']]] for k,v in group.items()])
def quality(group):
    return table(['Señal','Log loss 1X2','IC 95 % de la diferencia','RPS 1X2','Log loss del marcador'],[
         [names[k],pair(x['ll']),interval(x['ll']),pair(x['rps']),pair(x['ll_goles'])]
         for k,g in group.items() for x in [g['metricas']]])
def accuracy(group):
    return table(['Señal','Δ 1X2 (pp)','IC 95 %','Δ top 3 (pp)','IC 95 %','Nuevos aciertos top 3','Aciertos perdidos top 3'],[
       [names[k],dec(100*a['delta']),interval(a,True),dec(100*b['delta']),interval(b,True),b['ganados'],b['perdidos']]
       for k,g in group.items() for a,b in [(g['metricas']['1X2'],g['metricas']['top3'])]])
def leagues(data):
    return table(['Liga','Partidos','1X2','Top 1','Top 3'],[
       [lg,x[0],*[f'{x[i]} → {x[i+3]}' for i in [1,2,3]]] for lg,x in data.items()])
all5=r['todos']
common=r['comunes']
assert {d['n'] for d in common.values()}=={316}
assert len({(d['metricas']['1X2']['antes'],d['metricas']['top3']['antes']) for d in common.values()})==1
assert all(g['metricas']['top3']['delta']<0 for g in all5.values())
intro=f"""# LuckyGuy | Comparación de V2 con tres mercados y dos factores de juego

Temporada 2026/27, desde la jornada 2 hasta el 22 de diciembre de 2026. Evaluación cerrada el {r['fecha'][:10]} UTC. Investigación privada.

**Decisión. Mantener V2.** Las cinco alternativas pierden aciertos en los tres marcadores principales. El hándicap es la señal más interesante para la distribución de probabilidades. En 1.221 partidos acierta nueve marcadores principales adicionales, pero pierde nueve top 3 y dos signos. Bajar el log loss indica que asignó, en conjunto, más probabilidad a lo que ocurrió. Esa métrica puede mejorar aunque cambie poco o empeore la primera opción.

La V2 activa se reprodujo en los 1.320 partidos de referencia. Acertó 727 signos (55,08 %), 125 marcadores principales (9,47 %) y 370 entre los tres primeros (28,03 %). El log loss 1X2 fue 0,96836. Las cuotas faltantes se excluyen de cada par. Las flechas indican **V2 activa → ensayo en exactamente los mismos encuentros**.

## Comparación de los tres mercados sobre la misma muestra

316 encuentros, 23 fechas del 20 de noviembre al 21 de diciembre. Esta intersección se usa para comparar mercados entre sí. El hándicap corrige cuatro signos y estropea uno. La diferencia neta de tres queda dentro del margen de incertidumbre.

{overall(common)}

{accuracy(common)}

{quality(common)}

## Toda la cobertura de cada señal

{overall(all5)}

{accuracy(all5)}

{quality(all5)}

Las diferencias se calculan como ensayo menos V2. En aciertos, un aumento es mejor. En log loss y RPS, una disminución es mejor. Los intervalos se obtuvieron con 10.000 remuestreos pareados de fechas completas, semilla 2627. Los intervalos de los dos aciertos principales incluyen cero en los cinco ensayos. El intervalo [0 a 0] indica que ningún acierto cambió en esta muestra, sin garantizar igualdad futura. El [archivo de métricas](evaluacion.json) incluye intervalos al 99,5 % para los diez contrastes principales y los intervalos del resto de métricas.

## Procedencia y límites

- [Football-Data, definiciones de columnas](https://www.football-data.co.uk/notes.txt). Se usaron los precios previos al cierre de bet365 de más y menos 2,5 y las cuotas asiáticas con su línea AHh. Se excluyeron todas las columnas de cierre. El archivo identifica el tipo de cuota pero carece de hora individual. Estos cruces son retrospectivos y no demuestran que el precio estuviera disponible al emitir el pronóstico. Faltaron las 96 observaciones danesas y un partido de Rayo Vallecano y Athletic por diferencia de fecha. Otras dos filas carecían del par asiático completo y válido.
- [Open Matchday, repositorio de oladeeayo](https://github.com/oladeeayo/open-matchday). Se consultaron versiones históricas del archivo de cuotas, con revisión publicada en fecha anterior al partido y antigüedad máxima de 14 días. Se exigió identificar liga, fecha, jornada, equipos y evento de forma inequívoca, además de las dos opciones de tiempo completo en dos casas o más. Se tomó la mediana sin margen por casa. Hay 335 cruces en ocho ligas. Bélgica y Portugal quedan fuera de este mercado. Los recuentos por jugador y los parciales históricos también proceden de Open Matchday.
- Son comparaciones sobre una temporada ya estudiada. El uso de archivos históricos tampoco descarta correcciones posteriores del proveedor. La evaluación prospectiva requiere capturas con sello horario, al menos 300 nuevos pares, intervalo de mejora por fechas, protección del top 3 y aprobación del responsable. No se han activado candidatos ni modificado previsiones registradas.

## Cómo hice el entrenamiento y cómo usaría el panel

1. Partiría de las dos salidas de V2. Los goles por equipo forman la matriz Poisson para ordenar los marcadores. Para el 1X2 se utiliza la rama UEFA calibrada. El favorito se elige por la suma de probabilidades de todos sus marcadores. Por eso un equipo puede ser favorito y el 1–1 ser el marcador individual más probable.
2. Para probar cada mercado quité el margen normalizando las inversas de sus dos cuotas. Fijé antes de evaluar un peso de 80 % para la probabilidad del modelo y 20 % para la del mercado. Reponderé las celdas de cada matriz con el menor cambio relativo que cumple esa restricción. El hándicap incluye devoluciones y liquidaciones de medias apuestas en líneas de cuarto. Cada mercado se prueba solo. El precio de 1X2 no interviene.
3. Para los factores propios entrené dos ajustes independientes. En cada fecha utilicé la tasa de gol de V2 como base de una regresión Poisson con un coeficiente y penalización 12. La media, la escala y el coeficiente proceden exclusivamente del historial previo. Para la liga objetivo también se exigió una jornada anterior. Mínimo de 100 partidos utilizables para ajustar y al menos dos partidos previos por equipo. Los ajustes finales para futuras pruebas quedan separados del cálculo histórico.
4. **Concentración de remates.** Estimé la probabilidad de que dos tiros distintos pertenezcan al mismo futbolista. Solo se usan partidos con identificación individual y suma coincidente con los tiros del equipo. Un valor alto indica que el ataque se reparte entre pocos jugadores. El factor no presupone que vayan a jugar.
5. **Cambio tras el descanso.** Comparé el diferencial de goles de la segunda parte con el de la primera en partidos anteriores. Dividí la suma por los encuentros válidos más cinco y comparé ambos rivales. Es una medida aproximada de cómo terminan sus partidos. Los parciales del encuentro que se predice nunca entran en ese cálculo.
6. Para un pronóstico nuevo conservaría V2. Mi siguiente hipótesis sería medir cuánto volumen de remates pierde el once anunciado respecto al habitual, descontando lo que aporta el reemplazo. Exigiría la hora verificable del anuncio y pronósticos separados antes y después del once. Solo tiene sentido ensayarlo con nueva evidencia frente a las pruebas previas de alineaciones. No utilizaría el resultado real para reajustar el mismo partido.

## Desglose por liga

Los valores por liga son aciertos. La diferencia de cobertura entre factores explica los distintos denominadores. Las ligas sin observaciones no aparecen en el bloque correspondiente.
"""
sections=[]
for k,v in all5.items():
    text=f"\n### {names[k]}\n\n{v['n']} partidos, {v['dias']} fechas, del {v['inicio']} al {v['fin']}. "
    if 'cortes' in v:
        a=v['ajuste_final_sin_activar']
        beta=a['beta_centro_escala'][0]
        text+=f"Se evaluaron {v['cortes']} cortes por fecha, liga y jornada. El ajuste final reservado utiliza {a['n']} partidos y estima un coeficiente estandarizado de {dec(beta,5)}."
    sections.append(text+'\n\n'+leagues(v['ligas'])+'\n')
outro="""
## Verificación

[Protocolo y cierre de diseño](../experimentos.md) | [Resultados numéricos](evaluacion.json) | [Código de evaluación](modelo.py) | [Vista móvil](preview/pronostico-375.png) | [Vista de escritorio](preview/pronostico-1100.png)

Las nueve pruebas del ensayo y las 84 del módulo de producción pasaron. En Edge se probaron 320, 375, 720 y 1.100 píxeles con la interfaz del servidor local y respuestas simuladas. Se verificaron los tres favoritos posibles, los nombres largos, la jornada sin pronóstico, la simulación, el cambio de modelo y la pestaña de resultados. La comprobación no usó una cuenta real de Telegram.

El archivo de evaluación se conserva sin repetir el ensayo. Este informe se puede volver a generar desde sus agregados con `python modelo_europa/v2/paso15/senales_2627/informe.py`.
"""
(here/'INFORME.md').write_text(intro+''.join(sections)+outro,encoding='utf-8')
print('Informe generado con los agregados de',r['fecha'])
