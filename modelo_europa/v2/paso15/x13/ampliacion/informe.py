"""Tablas de lectura. Exclusivamente a partir de agregados."""
from pathlib import Path
from collections import Counter
import csv,json
here=Path(__file__).resolve().parent
def load(name):
    with (here/name).open(encoding='utf8') as fp:return list(csv.DictReader(fp))
z=load('resultados.csv')
cov=load('cobertura.csv')
names={'remates':'Remates','arco':'Al arco','corners':'Córners','faltas':'Faltas','amarillas':'Amarillas',
       'fueras':'Fueras de juego','bloqueados':'Bloqueados','paradas':'Paradas','posesion':'Posesión','X8B_1X2':'1X2 de X8-B'}
def metric(k,t='LC',b='R',lg='TOTAL',field=None):
    if k=='X8B_1X2':t='L'
    field=field or ('rps' if k=='X8B_1X2' else 'mae')
    return next(r for r in z if r['objetivo']==k and r['liga']==lg and r['modelo']==t and r['referencia']==b and r['metrica']==field)
def number(x):return ('%.5f'%float(x)).replace('.',',')
def delta(r):return number(r['delta'])+' ['+number(r['inferior'])+', '+number(r['superior'])+']'
report=[]
def add(text):report.append(text)
def table(columns,entries):
    add('| '+' | '.join(columns)+' |')
    add('|:--'+'|--:'*(len(columns)-1)+'|')
    for row in entries:add('| '+' | '.join(map(str,row))+' |')
    add('')
add("""# X13 · Qué cambia al recuperar las estadísticas

**Resultado retrospectivo en 2025/26.** Faltas, fueras de juego y paradas redujeron el error medio sin perder aciertos exactos en el conjunto de partidos. Los tres conservaron el intervalo de pérdida bajo cero al ajustar por diez comparaciones. Ninguno demostró un aumento estadísticamente concluyente de la tasa de aciertos exactos. Las mejoras de los tres proceden principalmente del historial de liga. No se activó ninguna variante.

[Protocolo previo](PROTOCOLO.md) en 3f4b9ef. [Métricas por liga](resultados.csv), [resumen](resumen.csv), [inventario por temporada](cobertura.csv), [control entre fuentes](control.csv) y [tamaño del entrenamiento](entrenamiento.csv). La referencia de este trabajo es X13, sin intervención en V2.

## Comparación en partidos idénticos

R es la receta de X13 de cada objetivo. Para los tres campos antes vacíos es el especialista X7.3 progresivo con al menos 100 partidos de esa temporada y solo días anteriores. L utiliza el historial de liga ampliado. LC añade ejemplos de UEFA y copas con peso 0,50 y 0,25. Cada columna muestra error absoluto medio por equipo, salvo 1X2, donde se muestra RPS por partido. Un valor menor es mejor. La diferencia y los aciertos comparan LC con R, salvo 1X2, que compara L con R con el mismo calendario de X8-B.
""")
def mainrow(k):
    r=metric(k)
    h=metric(k,field='acierto')
    return [names[k],r['partidos'],number(r['base']),number(metric(k,'L')['candidato']),number(r['candidato']) if k!='X8B_1X2' else '—',
        delta(r),h['aciertos_ref']+' → '+h['aciertos'],h['casos']]
table(['Objetivo','Partidos','R','L','LC','Δ [IC 95 %]','Aciertos','Casos'],map(mainrow,names))
add("""Se compararon una sola vez las predicciones congeladas. Los intervalos son percentiles de 10.000 remuestreos de fechas completas con semilla 2627. El resultado favorable exige todo el intervalo del error bajo cero y al menos los mismos aciertos. Se informa también un intervalo del 99,5 % por contraste para la sensibilidad Bonferroni. Los aciertos se calculan con redondeo al entero más próximo. La posesión está en puntos porcentuales.

- La incorporación de UEFA y copas frente a L no pasó ambas condiciones en ninguna estadística. En faltas, LC redujo el error frente a L, pero bajó de 711 a 702 aciertos. En paradas, L obtuvo 961 aciertos frente a 956 de LC.
- La posesión y los bloqueados redujeron el error, pero perdieron 16 y 21 aciertos respectivamente. En remates, al arco, amarillas y córners el IC de la diferencia LC frente a R incluye cero.
- En 1X2 se pasó de 1.613 a 1.627 signos de 3.173. El log loss cambió de 0,9962 a 0,9961. El RPS empeoró ligeramente y su intervalo incluye cero. Se mantuvo el criterio primario. El núcleo Poisson de X13 solo consume goles y sus datos de entrada no cambiaron. No se repitió la prueba de marcadores ni la de los 1.320 partidos de 2026/27.

## Consistencia por liga

Diferencia de MAE de LC menos R. Un signo negativo favorece el historial ampliado. Los tamaños de muestra dependen de la estadística y pueden consultarse en resultados.csv.
""")
clubs=['ENG','ESP','ITA','GER','FRA','NED','POR','BEL','TUR','DEN']
table(['Liga','Faltas','Fueras','Paradas'],[[lg,*[number(metric(k,lg=lg)['delta']) for k in ('faltas','fueras','paradas')]] for lg in clubs])
rows=[metric('faltas',lg=lg) for lg in clubs if lg!='DEN']
diff=sum(float(r['delta'])*int(r['partidos']) for r in rows)/sum(int(r['partidos']) for r in rows)
add(f"""En faltas bajó el error en cuatro ligas. Al excluir Dinamarca, la diferencia agregada ponderada es {number(diff)}. Es una comprobación descriptiva posterior, sin elegir modelo por país. En fueras de juego y paradas el error bajó en nueve y ocho ligas respectivamente.

## Datos realmente incorporados

Se conservaron los valores de X13 en los cruces previos. Cada cifra de campo indica partidos adicionales con las dos cifras de equipo. Los 15.373 partidos de liga vinculados forman parte de los 16.104 ya inventariados. Los 902 de UEFA y 387 de copa incluyen también la temporada de prueba, que no se emplea para ajustar los árboles históricos. Solo pasaron a la ampliación encuentros de ambos clubes identificados en las diez ligas, finalizados en tiempo reglamentario, con datos de acciones y controles de consistencia.
""")
def inv(t,rs):
    return [t,*[sum(int(r[k]) for r in rs) for k in ('vinculados','remates','arco','corners','faltas','amarillas','expulsiones','posesion','fueras','bloqueados','paradas')]]
table(['Torneo','Cruces','Remates','Al arco','Córners','Faltas','Amar.','Rojas','Pos.','Fueras','Bloq.','Paradas'],
    [inv(code,[r for r in cov if r['competicion']==code]) for code in clubs+sorted(set(r['competicion'] for r in cov)-set(clubs))]+
    [inv(title,[r for r in cov if r['tipo']==kind]) for kind,title in [('L','Ligas'),('C','Copas'),('U','UEFA')]])
add("""- UEFA aporta Champions, Europa y Conference. En copas nacionales hubo FA Cup y Copa de la Liga de Inglaterra, Copa del Rey, Copa de Italia, Copa de Alemania, Copa de Francia, Copa de Países Bajos y Copa de Portugal. No se validaron archivos equivalentes para las copas de Bélgica, Turquía y Dinamarca.
- Se apartaron dos partidos de liga con marcador contradictorio. En 8.604 cotejos con 11footy, donde hubo pares comparables, coincidieron los dos equipos en 99,6 % de fueras, 99,1 % de bloqueados y 99,5 % de paradas. Se descartaron 143 pares discrepantes de esos campos y 11footy aportó 1.953 pares ausentes. Puede haber un proveedor común. No equivale a una auditoría independiente. En remates solo coincidieron ambos equipos en 83,9 % de los 9.902 cruces con X13, motivo para conservar la definición anterior si ya había cifra.
- Las paradas de Soccer Dataset se aceptaron cuando hubo registro explícito y al menos 85 minutos de portero por lado. Los campos vacíos no se sustituyeron por ceros. El filtro de posesión, la identificación de rivales, las prórrogas excluidas y las ausencias de fuente introducen selección de muestra.
- Los cierres por fecha simulan el momento deportivo. Estos archivos se publicaron retrospectivamente y no acreditan disponibilidad comercial o en tiempo real en cada jornada. 2025/26 se había usado en otros estudios. Los valores de R pueden diferir del informe anterior por la incorporación de etiquetas de evaluación. La referencia progresiva usa fechas porque no hay numeración homogénea de jornadas.

## Procedencia y límites de uso

[Soccer Dataset](https://huggingface.co/datasets/eatpizzanot/soccer-dataset) de eatpizzanot, con atribución a API-Football y Football-Data. El compilador declara CC BY 4.0 para esta edición. [11footy](https://github.com/fm-devlab/11footy-dataset) de fm-devlab, capa feed, CC BY-NC 4.0. Estudio privado de investigación, sin redistribuir originales ni asumir autorización comercial de terceros. Fechas y huellas de las ediciones en ediciones.json. Las demás fuentes son las del inventario de X13.

El código usa los lectores y el entorno de X13 más DuckDB 1.4.4. El orden de ejecución fue fuentes, enlace, entrenar y medir. Los archivos de trabajo privados se mantienen fuera de Git. La huella de las predicciones figura en cierre.json. Los controles de test_ampliacion.py y test_x13.py usan datos sintéticos y huellas, sin volver a medir el corte.
""")
(here/'README.md').write_text('\n'.join(report),encoding='utf8',newline='\n')
