"""Produce el informe únicamente desde agregados ya cerrados."""
from pathlib import Path
import csv,json

here=Path(__file__).resolve().parent
def read(name):
    with (here/name).open(encoding='utf8') as f:return list(csv.DictReader(f))

metrics={(r['corte'],r['seccion'],r['variante'],r['metrica']):r for y in [2024,2025,2026]
         for r in read(f'metricas_{y}.csv') if r['liga']=='TOTAL'}
pick=json.loads((here/'eleccion.json').read_text(encoding='utf8'))
names=['Poisson 1X2','Poisson marcador','X8-B 1X2','Remates','Al arco','Córners','Faltas','Amarillas','Posesión']
label=dict(zip(pick,names,strict=True))
def get(c,k,m=None,v=None):
    metric=m or {'marcador':'ll_marcador','poisson_1X2':'rps','X8B_1X2':'rps'}.get(k,'mae')
    return metrics.get((c,k,v or pick[k]['winner'],metric))
def num(value):return f'{float(value):.5f}'.replace('.',',')
def gap(r):return f"{num(r['diferencia'])} [{num(r['delta_inf'])}, {num(r['delta_sup'])}]"
def value(r):return num(r['valor']) if r else '—'
def hits(c,k):
    parts=[]
    for field in (['acierto','top3'] if k=='marcador' else ['acierto']):
        r=get(c,k,field)
        parts.append(r['aciertos']+' / '+r['aciertos_ref'])
    return ' · '.join(parts)
out=[]
def add(x):out.append(x)
def table(cols,rows):
    out.append('| '+' | '.join(cols)+' |')
    out.append('|:--'+'|--:'*(len(cols)-1)+'|')
    for row in rows:out.append('| '+' | '.join(map(str,row))+' |')
    out.append('')

add("""# X13 · ¿Mejoran los modelos con más datos?

**Ninguna ampliación pasó el criterio completo en 2025/26.** Las probabilidades de Poisson mejoraron frente a su propia base, pero el 1X2 perdió diez aciertos. El marcador sumó cuatro aciertos entre las tres opciones y perdió uno en la primera. No se emite ningún sello de X13. V2, sus registros, sus tareas y la Mini App siguen intactos.

El [protocolo](PROTOCOLO.md) quedó en `6abcaed`, la [elección](eleccion.json) en `59c740b` y el [descarte](cierre_2025.json) en `5a8b86b`, antes de la comparación final. X13 sustituye los pendientes X10, X11 y de calibración.

## Qué aporta cada ampliación

[Inventario por liga, copa y temporada](cobertura.csv). Cada campo exige los dos equipos. ND indica ausencia de archivo utilizable. Cero indica cero parejas disponibles en ese fichero. Los partidos de segunda se restringen a los que disputaron clubes que subieron al año siguiente. Los partidos inventariados y los que entran al modelo difieren por identidad, marcador a 90 minutos y cobertura.

""")
cov=read('cobertura.csv')
def total(y,k,f):
    return sum(int(r[f]) for r in cov if r['inicio']==str(y) and r['tipo']==k and r[f] not in ('','ND'))
table(['Campaña','Liga','Remates','Al arco','Córners','Faltas','Amarillas','Rojas','Posesión','UEFA','Copas','Segunda','Ascendidos enlazados'],
      [[f'{y}/{y-1999}',*[total(y,'L',k) for k in ['partidos','remates','arco','corners','faltas','amarillas','expulsiones','posesion']],
        *[total(y,k,'partidos') for k in 'UCD'],total(y,'D','ascendidos_vinculados')] for y in range(2021,2026)])
add("""- **A** empieza en 2023/24 con liga. **B** incorporó 6.474 partidos con goles y 965 con remates, al arco, córners y posesión. La ampliación no añadió faltas ni tarjetas.
- **C** parte de B en las tres selecciones de goles y resultado. Antes de validar, añadió 484 partidos UEFA y 175 de copa. **D** parte de C y añade 2.199 de segunda. Para confirmar, C disponía de 693 UEFA y 294 de copa, y D de 2.933 de segunda adicionales. Para el bloque final fueron 821, 297 y 3.247. Estos son los antecedentes anteriores a cada campaña. En X8-B los extras actualizan ratings y en Poisson entran al ajuste.
- **Límites en X7.3.** Durante el ajuste anterior a 2024/25 faltaron conteos en copas nacionales y solo se cruzaron 64 partidos de segunda con remates. Se omitieron C y D para estadísticas. Sin etiquetas históricas para fueras de juego, bloqueados ni paradas, y sin especialista de expulsiones en X7.3. Se registran sus coberturas, sin comparar esas secciones. Los algoritmos de conteo emplean la media de LightGBM. El parámetro de dispersión de X7.3 no interviene en MAE, redondeo ni calibración de la media.
- [Fuentes de validación](fuentes_2024.csv), [confirmación](fuentes_2025.csv) y [comparación final](fuentes_2026.csv). L, U, C y D indican liga, UEFA, copa y segunda. Las columnas de curso en Poisson y X8 son inventario de esa campaña, disponible progresivamente. En estadísticas se cuentan las etiquetas para entrenar los árboles de campañas cerradas. Los perfiles de club se actualizan en la campaña en curso.

## Validación 2024/25

A–D corresponden a los mismos partidos de cada objetivo. Cada celda muestra la pérdida primaria, menor es mejor. RPS para 1X2, log loss para marcador y error absoluto medio por equipo para estadísticas. Un guion identifica una variante sin datos suficientes. V2 solo tiene referencia comparable en 2026/27. [Rejilla](rejilla.csv) y [métricas por liga](metricas_2024.csv).

""")
table(['Sección','Partidos','A','B','C','D','V2','Elegida'],
      [[label[k],get('2024',k)['partidos'],*[value(get('2024',k,v=v)) for v in 'ABCD'],'—',pick[k]['winner']] for k in pick])
add("""La ventana ganadora de cada familia abarcó todo el historial de su variante. Poisson A utilizó 180 días para 1X2 y 365 para marcador. Las ampliaciones elegidas usaron 365 días. En 1X2 el contraste incluye esa elección de semivida, de modo que no separa por completo el efecto de los datos y el del decaimiento. X8-B conservó sus hiperparámetros y reinició los ratings al principio de cada ventana. A falta de jornadas uniformes, las seis primeras apariciones de cada club en la campaña inicial alimentaron solo los ratings. Esto cambia ligeramente el arranque frente al calendario específico de X8.

## Confirmación 2025/26

Solo se midió la elección frente a A. Cada par de aciertos indica elegida / referencia. En marcador figura primero el principal y luego el top 3. En estadísticas se cuentan dos observaciones por partido. El intervalo corresponde a la diferencia de pérdida, elegida menos referencia. Para pasar, el límite superior debe ser inferior a cero y todos los aciertos deben mantenerse o subir.

""")
for c,title in [('2025','A'),('1320','V2'),('sellados','V2')]:
    if c=='1320':add("""## Comparación descriptiva 2026/27 frente a V2

### Desde la jornada 2 hasta el 22 de diciembre

La referencia son las previsiones archivadas de V2 con su 1X2 calibrado. Se verificaron fecha límite, identidad, goles y la masa Poisson de los tres marcadores archivados. Diez partidos carecen de amarillas conciliadas.

""")
    if c=='sellados':add("""### 26 y 27 de diciembre, con sello previo de V2

**Muestra insuficiente.** Solo hay dos fechas. El remuestreo no puede representar otras jornadas con dos grupos. Los intervalos son mecánicos y no permiten confirmar superioridad. X13 se reconstruyó retrospectivamente. Solo V2 había emitido estos pronósticos antes de jugar.

""")
    table(['Sección','Var.','Partidos','Elegida',title,'Diferencia [IC 95 %]','Aciertos elegida / '+title],
          [[label[k],pick[k]['winner'],get(c,k)['partidos'],value(get(c,k)),num(get(c,k)['valor_ref']),gap(get(c,k)),hits(c,k)] for k in pick])
    if c=='2025':add("""X8-B no superó el criterio de RPS y perdió signos. Las ampliaciones de remates, tiros al arco y córners aumentaron el error. En posesión se conservó A durante la validación. Para faltas y amarillas solo existía A. Las filas A contra A expresan identidad aritmética y no aportan evidencia.

""")
add("""En los 1.320 partidos, V2 acertó 727 signos y 370 marcadores entre tres. Poisson acertó 716 signos y D acertó 359 entre tres. Faltas y posesión mostraron menos error que V2, pero ambas corresponden a A. Esa diferencia no puede atribuirse a las campañas añadidas.

## Auditoría

- Tablas completas de [confirmación](metricas_2025.csv) y [comparación con V2](metricas_2026.csv), con log loss, RPS, aciertos e intervalos individuales y pareados. Cada fecha se remuestrea completa 10.000 veces con semilla 2627. Las filas TOTAL se ponderan por partidos, no por ligas. Los aciertos como tasa se expresan de 0 a 1. La posesión está en puntos porcentuales.
- Calibración de la media por tramos de cinco unidades en [2024/25](calibracion_2024.csv), [2025/26](calibracion_2025.csv) y [2026/27](calibracion_2026.csv). El sesgo es previsión menos observado. Se redondea al entero más próximo para aciertos. No interpretar una media bien calibrada como una probabilidad de acierto exacto.
- Pruebas de [aislamiento temporal](test_x13.py) con datos sintéticos. Se alteran los resultados del día y posteriores y se comprueban pronósticos, perfiles y entradas. Se comprueban ventanas, demora de segunda, masa, remuestreo y huellas. Cada cierre es de una sola escritura. Los recuentos por fecha son retrospectivos. Se conoce la fecha de juego, pero no siempre la de primera publicación ni las rectificaciones de los proveedores. La correspondencia de nombres se audita con calendarios completos sin usar resultados como entrada.
- 2023/24 y 2024/25 ya aparecieron en X1c, X8, H1/H2 y otros trabajos. [H1/H2](../historicos/INFORME.md) ya evaluaron 2025/26 con otra receta. Los 1.320 de 2026/27 se utilizaron reiteradamente. No consta una evaluación equivalente de 2021/22 o 2022/23 en los informes revisados. No hay corrección por comparaciones múltiples.
- La cobertura de calendarios es parcial, en particular Bélgica y Dinamarca en campañas antiguas y las copas de 2025/26. Los marcadores sin desenlace reglamentario identificable se excluyen de las ampliaciones. Las bajas, los mercados y la información en directo quedan fuera.

## Fuentes y reproducción

Se usaron las copias de investigación ya autorizadas. [D. Caribou](https://www.kaggle.com/datasets/davidcariboo/player-scores) para goles de liga 2021–23, edición CC0 basada en Transfermarkt. [OpenFootball](https://github.com/openfootball) para calendarios de copas, UEFA y segunda, CC0. [Football-Data](https://football-data.co.uk/) para liga desde 2023 según la autorización adicional declarada en el proyecto. [XG Mind](https://github.com/ddzyx/xgmind-football-xg-dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), con filtrado, cruce y agregación de remates, córners y posesión. Historial unificado HU, X6.2 y [Open Matchday](https://github.com/oladeeayo/open-matchday) para los registros locales y el corte de V2. Los finales posteriores proceden del registro de resultados ya conciliado. Véanse las [condiciones documentadas del proyecto](../x1/entrega/fase0/INFORME.md). No se distribuyen ficheros originales ni datos de partidos.

Desde la raíz, con Python 3.11, NumPy, SciPy, CatBoost 1.2.8 y LightGBM 4.6.0, definir X13_ROOT como ruta del proyecto local con las fuentes autorizadas. En PowerShell, las pruebas sintéticas y la lectura de agregados se ejecutan con estos comandos.

~~~powershell
$env:X13_ROOT = $PWD.Path
$m = 'modelo_europa.v2.paso15.x13'
python -B -m "$m.test_x13" -v
python -B -m "$m.informe"
~~~

El orden original en un directorio de trabajo nuevo fue descarga de calendarios de OpenFootball, datos, ajuste, seleccion y evaluar con argumentos 2024, 2025 y 2026 sucesivamente. Los cierres y la elección ya existen en la rama publicada. El código rechaza sobrescribirlos. Los datos privados son necesarios para reproducir el cálculo completo. El informe solo lee los agregados.
""")
(here/'README.md').write_text('\n'.join(out),encoding='utf8',newline='\n')
