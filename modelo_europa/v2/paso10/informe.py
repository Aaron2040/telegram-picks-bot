"""Informe autocontenido. El mismo HTML genera la edición impresa en A4."""
from pathlib import Path
import json,html
HERE=Path(__file__).resolve().parent
R=HERE/'resultados'
load=lambda f:json.loads((R/(f+'.json')).read_text(encoding='utf8'))
d=load('resumen');ca=load('calibracion');model=load('modelo');quality=d['calidad']
groups=d['series'];seas='Temporada J2+';full=groups[seas];H,V,T=full['modelos'];names=d['nombres']
months=['Agosto','Septiembre','Octubre','Noviembre','Diciembre']
meses=[f'2026-{i:02}' for i in range(8,13)]
ligas=list(groups)[7:17]
base,H2='Híbrido J2','Híbrido'
def num(x,k=0):
    return f'{x:,.{k}f}'.replace(',','@').replace('.',',').replace('@','.')
def pct(x,k=2):return num(x*100,k)+' %'
def diff(x,k=2):return ('+' if x>0 else '')+num(x,k)
def delta(x):
    return '<strong class="'+('g' if x>0 else 'b' if x<0 else 'fade')+'">'+diff(x,0)+'</strong>'
def note(s):return '<p class="note">'+s+'</p>'
def para(s):return '<p>'+s+'</p>'
def title(s):return '<h2>'+s+'</h2>'
def box(s,tag='Lectura'):
    return '<aside><b>'+tag+'</b><div>'+s+'</div></aside>'
def pair(*args):return '<div class="pair">'+''.join('<div>'+s+'</div>' for s in args)+'</div>'
def tab(head,body,cls=''):
    tr=lambda r,t:'<tr>'+''.join(f'<{t}>{v}</{t}>' for v in r)+'</tr>'
    return '<div class="scroll"><table class="'+cls+'"><thead>'+tr(head,'th')+'</thead><tbody>'+''.join(tr(r,'td') for r in body)+'</tbody></table></div>'
def intro(a,b):return '<h1>'+a+'</h1><p class="lead">'+b+'</p>'
def cards(rows):
    return '<div class="cards">'+''.join(f'<section><small>{t}</small><strong>{x}</strong><span>{y}</span></section>' for t,x,y in rows)+'</div>'
def tag(s):return '<span class="tag">'+s+'</span>'
def steps(rows):
    return '<div class="steps">'+''.join(f'<div><em>{i:02}</em><div><b>{h}</b><p>{t}</p></div></div>' for i,(h,t) in enumerate(rows,1))+'</div>'
def bars():
    rows=''
    for i,l in enumerate(['Primer marcador','Top 3 de marcadores','Resultado 1X2']):
        rows+='<div class="bars"><b>'+l+'</b><div>'
        for j,obj in enumerate([H,V]):
            x=obj['k'][i]/1320
            rows+=f'<div class="bar"><span><i class="m{j}" style="width:{100*x/.60}%"></i></span><b>{pct(x)}</b><small>{obj["k"][i]} aciertos</small></div>'
        rows+='</div></div>'
    return '<div class="legend"><b class="b">Híbrido J2</b><b class="g">V2</b><span>Escala común de 0 a 60 %</span></div>'+rows
pages=[]
def page(label,s):
    i=len(pages)+1
    pages.append(f'<article id="p{i}"><header><b>LuckyGuy <span>/</span> Laboratorio</b><strong>{label}</strong></header><main>{s}</main><footer><span>Fútbol europeo &nbsp; / &nbsp; 2026-27 &nbsp; / &nbsp; Datos al 22 dic 2026</span><b>{i:02} &nbsp; / &nbsp; NN</b></footer></article>')
page('Decisión de modelo',
intro('Híbrido J2 frente a V2','La V2 acierta más resultados 1X2 y más marcadores entre sus tres primeros. El Híbrido J2 conserva una ventaja pequeña al elegir un solo marcador.')
+cards([('Partidos comunes','1.320','Desde la jornada 2'),('Ventaja V2 en top 3','+17','1,29 puntos porcentuales'),('Ventaja V2 en 1X2','+24','1,82 puntos porcentuales')])
+title('Aciertos en los mismos partidos')+bars()
+box('Conservaría la V2 actual para los marcadores. El reentrenamiento mensual bajó de 370 a 362 aciertos en el top 3. El ajuste aislado de estadísticas sí merece una prueba en partidos nuevos.','Decisión')
+title('Qué cambia al ajustar solo las estadísticas')
+para('La V2 pasó de <b>6.882 a 7.019</b> cantidades exactas sobre 26.400 comparaciones por equipo. En diciembre pasó de 1.353 a 1.389 sobre 5.020. El ajuste mantiene intactas las probabilidades 1X2 y los marcadores de la V2.')
+note('Evaluación retrospectiva del 1 de agosto al 22 de diciembre. Los 120 partidos pendientes en esa copia se excluyeron de todos los aciertos. La Mini App conserva su configuración.')
)
def interval(i,pp=False):
    vals=d['intervalos'][seas][0]['delta'][i]
    return ' a '.join(diff(v*100,2) if pp else diff(v,5) for v in vals[1:])
page('Incertidumbre',
intro('Qué tan sólida es la ventaja','Los modelos acertaron juntos 289 marcadores en el top 3. La diferencia la explican los 81 aciertos exclusivos de la V2 y los 64 exclusivos del Híbrido J2.')
+tab(['Objetivo','Ambos','Solo Híbrido','Solo V2','Ninguno','IC 95 % en pp'],[[l,*d['intervalos'][seas][0]['tally'][i],interval(i+3,True)] for i,l in enumerate(['Top 1','Top 3','1X2'])])
+para('El intervalo del top 3 cruza el cero. La ventaja de la V2 es compatible con variación muestral. En 1X2 el límite inferior es ligeramente favorable. La incertidumbre también depende de las ligas y las fechas disponibles.')
+title('Calidad de las probabilidades')
+tab(['Métrica','Híbrido J2','V2','V2 menos H','IC 95 %'],[[l,num(H['metrics'][i],5),num(V['metrics'][i],5),diff(V['metrics'][i]-H['metrics'][i],5),interval(i)] for i,l in [(0,'Log loss del marcador'),(1,'Log loss 1X2'),(2,'RPS 1X2'),(6,'Brier 1X2')]]+[['Error de calibración',pct(H['ece']),pct(V['ece']),'+1,19 pp','Sin estimar']])
+note('En estas cinco métricas, menos es mejor. IC calculado con 5.000 remuestreos emparejados de 87 fechas, conservando juntos todos los partidos del día. No se ajustó por comparaciones múltiples.')
+title('Por qué importa la muestra')
+para('El Híbrido habitual contiene predicciones completas en 92 partidos. En ese subconjunto acierta 29 top 3 frente a 26 de la V2 y 48 resultados 1X2 frente a 50. Para cubrir la temporada usamos la reconstrucción cronológica Híbrido J2 en las 1.320 filas.')
+box('El 32,2 % anterior procedía de otra muestra y otro perfil. Sobre 1.320 partidos, la V2 llegó al 28,03 %. Para superar el 32,2 % en esta muestra necesitaría 426 aciertos, 56 más.','Referencia')
)
def matrix(m):
    return tab(['Real / elección','1','X','2','Sens.'],[[l,*row,pct(row[i]/sum(row),1)] for i,(l,row) in enumerate(zip(['Local','Empate','Visita'],m['matrix']))])
page('Resultados 1X2',
intro('El punto ciego son los empates','En 307 encuentros el partido acabó igualado. Ninguno de los dos modelos eligió X como su primera opción. La V2 sí le asignó un 23,15 % de probabilidad media.')
+pair(title('Híbrido J2')+matrix(H),title('V2')+matrix(V))
+note('Cada fila representa el resultado real. Las columnas indican la opción con más probabilidad. La sensibilidad mide qué parte de los resultados de la fila se identificó correctamente.')
+title('Distribución del resultado')
+tab(['Signo','Frecuencia real','Prob. media H','Prob. media V2','Elegido H','Elegido V2'],[[s,pct(sum(H['matrix'][i])/1320),pct(H['confidence'][i]),pct(V['confidence'][i]),sum(x[i] for x in H['matrix']),sum(x[i] for x in V['matrix'])] for i,s in enumerate(['Local','Empate','Visitante'])])
+para('La V2 acierta 35 victorias locales más y 11 victorias visitantes menos. Elegir siempre al local habría acertado 575 partidos de 1.320 (43,56 %). La V2 supera esa regla en 146 partidos.')
+title('Por qué se repite el 1-1')
+para('El 1-1 fue el marcador individual más probable en 853 pronósticos del Híbrido y 913 de la V2. Para elegir el signo se suman todos los marcadores del mismo resultado. Una victoria local puede acumular más probabilidad entre 1-0, 2-0, 2-1 y otros resultados, aunque el 1-1 sea la casilla más alta.')
+box('Agrupé los marcadores bajos, el resto de empates y los otros resultados y ajusté sus probabilidades con meses previos. Hubo 549 primeros pronósticos de 1-1, 365 aciertos en el top 3 y 716 en 1X2. La X siguió sin liderar. Descarté esta variante.','Prueba de calibración')
)

rel=load('confianza')
def probrow(i,lab):
    row=[lab]
    for item in rel:
        n,pred,actual=item['bins'][i]
        row+=[n,pct(pred,1),pct(actual,1)] if n else [0,'-','-']
    return row
page('Confianza y acierto',
intro('Cuándo confiar en el porcentaje','El porcentaje junto a un marcador indica la probabilidad que le asigna el modelo. Para evaluar los tres primeros sumamos sus probabilidades y medimos si alguno ocurrió.')
+tab(['Modelo','Top 1 previsto','Observado','Top 3 previsto','Observado'],[[label,pct(rel[i]['media1']),pct(m['metrics'][3]),pct(rel[i]['media3']),pct(m['metrics'][4])] for i,(label,m) in enumerate(zip(['Híbrido J2','V2'],[H,V]))])
+para('En promedio la V2 asignó un 30,04 % a sus tres opciones y acertó un 28,03 %. La diferencia de 2,01 puntos sugiere algo de exceso de confianza. Para el primer marcador pronosticó un 11,22 % y acertó un 9,47 %.')
+title('Top 3 según la probabilidad anunciada')
+tab(['Prob. conjunta','N H','Prev. H','Real H','N V2','Prev. V2','Real V2'],[probrow(i,label) for i,label in enumerate(['Menos del 25 %','25 a menos de 30 %','30 a menos de 35 %','35 % o más'])])
+note('Cada modelo agrupa partidos según su propia probabilidad. Los tamaños de grupo pueden diferir. La última fila de la V2 tiene 76 partidos y el porcentaje observado es sensible a pocos resultados.')
+title('Confianza en el signo favorito de la V2')
+tab(['Probabilidad 1X2','Partidos','Previsión media','Acierto real','Diferencia'],[[str(i*10)+' a menos de '+str((i+1)*10)+' %',n,pct(p),pct(r),diff(100*(r-p))+' pp'] for i,n,p,r in V['bins']])
+box('En 156 pronósticos con confianza de 60 a menos de 70 %, la V2 acertó el 79,49 % de los signos. Una observación así requiere validación en otra muestra antes de corregir la confianza futura.','1X2')
)

def statgrid(total=False):
    key='total' if total else 'exact';n=1320 if total else 2640
    return tab(['Estadística','H aciertos','V2 aciertos','Dif.','MAE H','MAE V2'],
        [[l,*[num(m[key][i])+' / '+pct(m[key][i]/n,1) for m in [H,V]],delta(V[key][i]-H[key][i]),*[num(m['stats'][3 if total else 1][i],3) for m in [H,V]]] for i,l in enumerate(names)])
page('Magnitudes por equipo',
intro('Aciertos por equipo','Cada partido aporta dos observaciones por categoría. El porcentaje mide cuántas de las 2.640 cantidades coincidieron exactamente con el entero previsto.')
+statgrid()
+note('El MAE es el promedio de la distancia absoluta entre la estimación decimal y el dato real. La diferencia en aciertos se calcula restando el Híbrido a la V2. H identifica al Híbrido J2.')
+title('Dónde gana cada modelo')
+para('La V2 reduce el error en goles, remates a puerta y córners. Acertó 33 cantidades de goles más y 30 de córners más. En remates totales coincide más veces con el entero real, aunque su error medio es ligeramente superior.')
+para('El Híbrido destaca en faltas, tarjetas, fueras de juego, bloqueados y paradas. Quitando las rojas, acertó 4.495 cantidades sobre 23.760, frente a 4.475 de la V2.')
+box('En rojas, cada modelo acertó 2.407 de las 2.640 predicciones. Prever siempre cero habría dado el mismo número de aciertos. Ese mercado eleva mucho el promedio. Conviene evaluar aparte los partidos en que sí hubo expulsión.','Efecto de los ceros')
)
page('Totales y cobertura',
intro('Totales de los dos equipos','Primero sumamos las dos previsiones decimales y después redondeamos. Cada columna de aciertos tiene 1.320 comparaciones por categoría.')
+statgrid(True)
+para('El Híbrido sumó 2.757 aciertos de 13.200 y la V2 llegó a 2.742. En córners la V2 consiguió 18 aciertos adicionales. El Híbrido acertó 14 totales más de faltas y 15 más de amarillas.')
+title('Dos previsiones compartidas')
+tab(['Categoría','Datos reales','Con previsión y dato','Aciertos por equipo','MAE'],[
['Posesión','1.320','1.320','96 de 2.640','7,12 pp'],['Saques de banda','123','119','21 de 238','3,99']])
+note('Posesión redondeada al punto porcentual. A una décima hubo 6 coincidencias. En saques se disponía de 1.097 previsiones, pero solo 119 se podían evaluar. Los 4 partidos con registro real sin previsión se excluyeron.')
+box('Ambos modelos reciben la misma salida de posesión y saques de banda. Sus cifras no sirven para declarar un ganador. Tampoco se sumaron a los diez conteos principales.','Cobertura')
)
def table_group(keys,labels=None,cls=''):
    def r(key,label):
        group=groups[key];n=group['n'];a,b=group['modelos'][:2]
        return [label,n,num(a['k'][1])+' / '+pct(a['k'][1]/n,1),num(b['k'][1])+' / '+pct(b['k'][1]/n,1),delta(b['k'][1]-a['k'][1]),pct(a['k'][2]/n,1),pct(b['k'][2]/n,1)]
    return tab(['Corte','N','Top 3 H','Top 3 V2','Dif.','1X2 H','1X2 V2'],[r(k,l) for k,l in zip(keys,labels or keys)],cls)
page('Ligas y meses',
intro('La ventaja varía por liga','En el top 3 la V2 quedó por delante en cinco ligas, empató en dos y quedó por detrás en tres. La mayor mejora fue en Francia y el mayor retroceso en Italia.')
+table_group(ligas)
+title('Resultados por mes')+table_group(meses,months)
+note('Cada celda de top 3 indica el número de aciertos y su porcentaje. La diferencia es el cambio en número de partidos. Superliga corresponde a Dinamarca y Süper Lig a Turquía.')
+box('De agosto a noviembre la V2 ganó por tres aciertos de top 3. Diciembre aportó otros 14, que explican la mayor parte de la ventaja acumulada. En 1X2 los dos acertaron 124 de 251 partidos en diciembre.','Concentración temporal')
)
page('Seguimiento por jornada',
intro('De la jornada 2 al último corte','Los partidos se agrupan por la jornada del campeonato. El entrenamiento ordena por fecha real y respeta el número de jornada en el historial de la propia liga.')
+table_group([k for k in groups if k.startswith('J')],cls='dense')
+note('La copia solo contiene dos encuentros con la etiqueta J23. Se conservan como aparecen en la fuente. No hay observaciones de J18 a J22 en este corte. Las últimas jornadas mezclan menos ligas y muestras mucho menores.')
+box('De J2 a J10 hay 90 partidos por jornada. Los 90 encuentros de J1 se usaron como antecedentes de 2026-27 y se excluyeron de las métricas.','Punto de partida')
)
page('Entradas y controles',
intro('Qué información entra','La base de evaluación reúne 180 clubes de diez ligas europeas. El histórico anterior sirve para estimar fuerzas. Solo medimos los aciertos de la temporada 2026-27 desde J2.')
+cards([('Temporadas anteriores','9.593','Resultados de liga'),('2026-27','1.410','Encuentros terminados'),('Sin puntuar','120','Pendientes en el corte')])
+title('Origen y alcance')
+tab(['Familia','Contenido utilizado'],[
['Historial normalizado','7.992 partidos de XG Mind, 1.103 de OpenFootball y 498 de ESPN.'],['Panel 2026-27','Marcador, estadísticas, jugadores y contexto de la copia local de Open Matchday y sus complementos.'],['Fuentes auxiliares','Partes de bajas, actas y muestras de saques de banda cruzadas con el calendario.'],['Copas','Historial externo previo de cada equipo para el corrector del Híbrido. Estos partidos no engrosan los 1.320.']],'words')
+title('Disponibilidad real por equipo')
+para('Hay 2.600 onces previstos de once jugadores entre 2.640 fichas. Se registran partes de bajas para 980 equipos-partido y cobertura de ambos lados en 488 encuentros. Hay 1.627 registros de ausencias y 388 con un posible relevo. Un parte ausente no demuestra que el plantel esté completo.')
+para('Las 1.320 identidades y los datos reales coinciden entre la copia y el panel local. Se revisaron fechas, ligas, equipos y jornadas. La tabla reducida para auditoría tiene una fila repetida en sus magnitudes agregadas, pero todos los identificadores de partido son distintos.')
+box('Las diez alertas por amarillas se conservaron. Si se excluyen únicamente esos diez conteos, el MAE es 1,029 para H y 1,036 para V2. Los datos se verificaron dentro del proyecto, sin una nueva auditoría externa de actas.','Calidad del dato')
)
page('Cómo aprende el Híbrido J2',
intro('Rendimiento, contexto y copas','El modelo reconstruye el estado de cada equipo antes de jugar. Ajusta por separado el marcador y las cantidades estadísticas para cada lote de liga, día y jornada.')
+steps([
('Construir el historial disponible','Se usan partidos terminados con fecha anterior y, dentro de la misma liga, de jornadas inferiores. Se calculan 267 valores por equipo para describir producción propia, concesiones, localía, forma reciente, descanso, rival y contexto.'),
('Estabilizar el inicio','El modelo conserva referencias iniciales por local y visitante mientras acumula partidos. En 82 casos hubo menos de 70 partidos aptos para ajustar y se recurrió a las estimaciones de base.'),
('Combinar candidatos','Para los goles hay una referencia y 18 variantes. Cruzan forma, contexto o defensa con dos penalizaciones y tres pares de parámetros para nivel y distancia entre equipos. Para estadísticas hay una referencia y cinco variantes.'),
('Actualizar el peso según errores pasados','En goles se resta 0,60 al coste del marcador si figura entre los tres primeros. En cantidades se usa error absoluto relativo y se descuenta 0,18 al acertar el entero. Los pesos exponenciales favorecen menor coste acumulado.'),
('Aplicar el ajuste de copas','Tras 80 ejemplos se estiman correcciones sobre los errores previos con 16 entradas y una semivida de 80 días. Para los marcadores se usa la corrección de goles. La tabla de cantidades mantiene su propia media de liga.'),
('Simular y ordenar','Se simulan 500.000 escenarios de marcador por encuentro. Ritmo y dominio compartidos permiten dependencia entre equipos. Para los indicadores estadísticos se generan otros 100.000 escenarios desde las medias de liga.')])
+box('El campo <code>estimacion</code> alimenta los goles del marcador y <code>medias</code> la tabla estadística. Por eso el acierto en goles de un equipo puede diferir del acierto del marcador principal.','Salida del Híbrido')
)

page('Cómo aprende la V2',
intro('Un núcleo de goles por liga','La V2 evaluada incorpora el entrenamiento del archivo recibido. Estima una tasa de gol por lado y utiliza también la señal del Híbrido. Los modelos comparten parte de la información.')
+steps([
('Estimar la fuerza','Una regresión de Poisson con enlace logarítmico combina nivel de liga, localía, ataque del equipo y defensa del rival. La ventana máxima es de 1.100 días. Se requieren 30 partidos previos de la liga.'),
('Dar más peso al pasado reciente','Con semivida de 365 días, un partido de hace un año pesa la mitad. Se aplica una penalización de 12 a ataque y defensa. Los clubes sin presencia en la referencia previa parten con -0,10 en ataque y +0,10 en concesión.'),
('Aprovechar los remates anteriores','Cuando hay remates, el objetivo mezcla 50 % de goles reales y 50 % de un indicador de remate. Ese indicador pondera 25 % el volumen total y 75 % los tiros a puerta, ajustados por conversión histórica de liga. Si faltan, se usan los goles.'),
('Integrar la estimación híbrida','La media geométrica asigna un peso de 0,75 al nuevo núcleo y 0,25 a los goles previstos por el Híbrido, con un suelo de 0,05 para la segunda entrada. Los pesos suministrados tuvieron en cuenta agosto, septiembre y octubre.'),
('Calcular las probabilidades','Se multiplica la distribución de Poisson local por la visitante. Se suman las casillas por signo y se ordenan los cinco marcadores principales. Para el top 3 solo cuentan los tres primeros. El cálculo directo evita ruido aleatorio en esa clasificación.')])
+title('Qué se está midiendo')
+para('La conversión de remates es una aproximación agregada a la calidad ofensiva. El núcleo de goles del archivo no recibe xG de cada ocasión, la alineación confirmada del partido objetivo ni las cuotas del encuentro como variables directas. La etiqueta XG Mind identifica una fuente de resultados históricos.')
)
page('Estadísticas y salidas',
intro('Qué recibe y qué devuelve','La rama estadística de la V2 conserva las regresiones previas para nueve conteos y sustituye los goles por las tasas del nuevo núcleo. La última reconciliación impone coherencia entre categorías.')
+title('Señales para cada conteo')
+tab(['Bloque','Datos anteriores disponibles'],[
['Fuerza y forma','Localía, ataque, defensa rival, ataque de los últimos diez y forma defensiva del rival.'],['Presión','Tiros propios, tiros permitidos, remates a puerta y córners a favor y en contra.'],['Once probable','Goles y asistencias por 90, tiros a puerta por 90, minutos, cambios, faltas, concesión de los defensas y paradas del portero rival.'],['Disponibilidad','Bajas propias y del rival, titulares ausentes, posesión relativa. Los reemplazos son estimaciones.'],['Mercado','Frecuencia de la acción a favor y concedida por el rival. Se usa una referencia cuando falta historial para ajustar.']],'words')
+para('Cada regresión se actualiza por cortes mensuales. El bloque ampliado reúne 25 entradas por conteo. En diciembre la mezcla de estadísticas asignaba el 30 % a esa variante y el 70 % a la referencia de presión. El núcleo de goles usa su propio peso.')
+title('Contrato de salida de cada partido')
+tab(['Campo','Interpretación'],[
['probabilidad','Tres probabilidades que suman 1 en orden local, empate y visitante.'],['marcadores','Pares de goles local y visitante ordenados. V2 guarda probabilidad y H registra frecuencia de simulación.'],['estimacion','Dos filas, local y visitante, con diez medias en el orden de la tabla por equipo. Para las cantidades del Híbrido se lee medias.'],['corte y hasta','Fecha límite exclusiva y última fecha de referencia. La jornada, el partido y la liga permiten cruzar las salidas.']],'words')
+note('Se exige que los remates sean al menos los tiros a puerta y estos al menos los goles. Los bloqueados no pueden superar los remates fuera de puerta. Las paradas se calculan como los tiros a puerta rivales menos sus goles. Esta identidad puede fallar en actas con autogoles.')
)
def expgrid():
    body=[]
    for i,r in enumerate(model['seleccion']):
        a,b,c,e=r['parametros']
        body.append([months[i] if i<5 else 'Próximo corte',num(r['anteriores']),num(r['n']),a,b,pct(c,0),pct(e,0)])
    return tab(['Aplicación','Previos','Objetivos','Semivida','Penaliz.','Tiros','Núcleo'],body)
page('Reentrenamiento',
intro('108 ajustes de la V2','En cada mes se eligió la combinación con menor pérdida logarítmica del marcador en fechas anteriores. El top 3 solo desempata. Agosto conserva la versión de partida.')
+expgrid()
+note('Semivida en días entre 150, 365 y 600. Penalización de 6, 12 o 25. Peso del indicador de remates de 25, 50 u 80 %. Peso del núcleo de 50, 75, 90 o 100 %. Se recalculó la fuerza antes de cada corte de liga, fecha y jornada.')
+title('Cómo rindió la selección mensual')
+tab(['Ventana','Modelo','Top 1','Top 3','1X2','Log marcador'],[[lab,tagname,*row['k'],num(row['metrics'][0],5)] for k,lab in [(seas,'1.320 partidos'),('2026-12','251 en diciembre')] for tagname,row in zip(['Híbrido J2','V2 actual','V2 mensual'],groups[k]['modelos'])])
+box('La variante mensual perdió 8 top 3 y 3 resultados 1X2. La pérdida media de marcador cambió apenas de 3,08610 a 3,08597 y en diciembre empeoró. El criterio de acierto prioritario respalda conservar el núcleo publicado.','Decisión')
+note('Los 1.069 casos anteriores a diciembre fijaron la configuración para ese mes. El último renglón usa ya los 1.320 resultados y genera 120 previsiones experimentales sobre el calendario congelado. Sus futuros resultados no intervienen aquí.')
)
cal=ca['resultados']['J2+']
page('Ajuste aislado',
intro('Qué merece pasar a prueba','Conservando los marcadores publicados de la V2, se ajusta la escala de las estadísticas a partir de los meses anteriores. Así se separa la contribución de los conteos de la del núcleo de goles.')
+tab(['Por equipo','V2 base','V2 ajustada','Cambio','MAE base','MAE ajust.','Factor futuro'],[[name,V['exact'][i],cal['hits'][i],delta(cal['hits'][i]-V['exact'][i]),num(V['stats'][1][i],3),num(cal['mae'][i],3),num(model['seleccion'][-1]['factores'][i],2) if i not in (0,6,9) else ['Fijo','Fijo','Derivado'][(0,6,9).index(i)]] for i,name in enumerate(names)])
+para('Para cada estadística se probaron factores entre 0,90 y 1,10, en pasos de 0,01. Se eligió el mínimo MAE previo con una pequeña penalización de 0,05 por la distancia a 1. El factor futuro solo se aplica después del último resultado del corte.')
+cards([('Aciertos por equipo','+137','De 26,07 % a 26,59 %'),('Aciertos de totales','+78','De 2.742 a 2.820'),('Diciembre por equipo','+36','De 1.353 a 1.389')])
+box('Fueras de juego y remates bloqueados ganaron 52 y 34 aciertos. Remates y faltas perdieron 11 y 10. El cambio se evaluó después de ver el primer reentrenamiento. Validaría la variante en jornadas nuevas antes de mostrarla.','Uso experimental')
)
page('Métodos y reproducibilidad',
intro('Cómo leer y replicar la prueba','El análisis compara predicciones reconstruidas con resultados conocidos. Las fechas de corte limitan qué partidos entran en cada ajuste. La fecha de publicación original de cada campo no siempre está documentada.')
+title('Definición de las métricas')
+tab(['Indicador','Cálculo'],[
['Top 1 y top 3','El marcador real coincide en ambos lados con el primero o con alguno de los tres primeros. Cada partido cuenta una vez.'],['1X2','Se acierta cuando el signo con probabilidad máxima coincide con el real. Los empates se cuentan como una categoría.'],['Log loss','Media de -ln(p) del evento real. Para H se reconstruye la densidad con los parámetros del simulador, incluso fuera del top 3.'],['RPS y Brier','RPS promedia los errores cuadráticos acumulados en los dos umbrales de 1, X, 2. Brier suma los errores cuadráticos de las tres clases.'],['Calibración','Promedio ponderado de la distancia entre confianza y acierto de la elección 1X2 por intervalos de diez puntos.'],['Conteos','Se redondea hacia arriba desde media unidad. MAE usa la media decimal. Los diez conteos de un equipo están correlacionados.']],'words')
+title('Controles y archivos')
+para('Se reprodujeron las tasas publicadas de la V2 con diferencia máxima inferior a 0,0000000001. El control temporal no encontró solapamientos de fechas entre el periodo anterior y diciembre. Las diez ligas aparecen en ambos bloques.')
+para('Ejecuta en orden <code>entrenar_v2.py</code>, <code>evaluar.py</code>, <code>calibracion.py</code>, <code>verificar.py</code> e <code>informe.py</code> dentro del proyecto. El archivo <code>modelo.json</code> contiene las huellas de las entradas y los ajustes de cada corte. Los CSV conservan métricas sin redondear.')
+note('Se eligieron los ajustes de diciembre con datos hasta noviembre. Ese mes ya se había estudiado en versiones previas y los pesos de partida se eligieron en parte del periodo evaluado. La calibración posterior es exploratoria. Para una prueba prospectiva hay que congelar cada previsión antes del encuentro y medirla cuando se disponga de su acta.')
+note('Auditoría con la guía exploratory-data-analysis. Kassis, T., Agarwal, V., He, Y., Patel, D. y Brueckner, A. M. (2026). <a href="https://doi.org/10.48550/arXiv.2609.00065">Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents</a>. arXiv 2609.00065.'))

css="""
:root{--ink:#122940;--blue:#255eb4;--green:#006952;--light:#ecf7f2;--muted:#475d73;--line:#d8e2e9}
*{box-sizing:border-box}
html{font:14px/1.48 'Segoe UI',Arial,sans-serif;color:var(--ink);background:#edf1f5;font-variant-numeric:tabular-nums;scroll-behavior:smooth}
body{margin:0}article,#visor{position:relative;margin:24px auto;background:white;width:min(210mm,100%);padding:10mm 12mm 15mm;box-shadow:0 8px 34px #1229400a;scroll-margin-top:64px}
article{min-height:286mm}header,footer,nav,.legend{display:flex;justify-content:space-between;align-items:center;gap:1em}
header{padding-bottom:12px;border-bottom:2px solid var(--ink);margin-bottom:22px}
header b{font:700 17px Georgia,serif}header b span{color:#11a282;margin:0 .35em}
header strong,small,.tag,aside b{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:var(--green)}
footer{position:absolute;bottom:8mm;left:12mm;right:12mm;border-top:1px solid var(--line);padding-top:9px;font-size:11px;color:var(--muted)}
h1,h2,p{margin:0}h1{font-size:34px;line-height:1.12;letter-spacing:-1.25px;margin:0 0 12px}h2{font-size:18px;margin:21px 0 9px;letter-spacing:-.42px}
p{margin:11px 0}.lead{font-size:16px;color:#345069;line-height:1.44;margin-bottom:19px}
.note{font-size:12px;color:#455b71}.g,a{color:var(--green)}.b{color:var(--blue)}.fade{color:var(--muted)}
.cards,.pair{display:grid;gap:13px;grid-template-columns:repeat(3,1fr);margin:17px 0}
.pair{grid-template-columns:1fr 1fr}.pair>div{min-width:0}.pair table{margin:0}.pair h2{margin-top:0}
.cards section{padding:15px;background:#eef4fc;border-radius:9px}.cards section+section{background:var(--light)}
.cards section strong,.cards section span{display:block}.cards section span{color:var(--muted);font-size:12px}.cards strong{font-size:29px;line-height:1.25;margin:6px 0}
.legend{justify-content:flex-start;font-size:12px;margin:12px 0}.legend span{margin-left:auto;color:var(--muted)}
.legend b:before{content:'';display:inline-block;height:10px;width:10px;border-radius:2px;background:currentColor;margin-right:5px}
.bars{display:grid;grid-template-columns:28% 1fr;align-items:center;border-top:1px solid var(--line);padding:11px 0}
.bar{display:grid;grid-template-columns:1fr 74px 85px;text-align:right;align-items:center;margin:3px 0}
.bar span,.bar i{display:block;height:11px;border-radius:2px}.bar span{background:#ebeff3}.bar i.m0{background:var(--blue)}.bar i.m1{background:var(--green)}
.bar small{color:var(--muted);text-transform:none;letter-spacing:0;font-weight:500;font-size:12px}
aside{display:flex;padding:16px 17px;border-left:4px solid #008868;background:var(--light);gap:18px;margin:19px 0 12px;border-radius:0 7px 7px 0;font-size:13.5px}
aside b{flex:0 0 108px}code{font:12px Consolas,monospace;color:#134964}a{text-underline-offset:2px}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;margin:6px 0 10px;font-size:13px;line-height:1.33}
th,td{padding:8px 8px;text-align:right;white-space:nowrap;border-bottom:1px solid #e3eaf0}
th{color:white;background:#183651;font-size:11.5px;font-weight:600}th:first-child,td:first-child{text-align:left;font-weight:600}
tr:nth-child(even) td{background:#f4f7fa}table.dense td{padding:6px 8px}.words th,.words td{text-align:left;white-space:normal;padding:9px 11px}.words td:first-child{width:25%;color:#18476a}
.steps>div{display:flex;gap:16px;border-top:1px solid var(--line);padding:12px 0}
.steps em{font:700 19px Georgia,serif;color:var(--green)}.steps b{font-size:15px}.steps p{margin:4px 0 0;font-size:13.75px}
nav{background:#102941;position:sticky;top:0;z-index:5;color:white;justify-content:center;padding:13px;font-size:13.5px;flex-wrap:wrap}nav a,nav button{color:white;text-decoration:none;border:0;background:transparent;cursor:pointer;font:inherit}
nav a:hover,nav button:hover{text-decoration:underline}select{padding:11px 15px;font:inherit;color:var(--ink);border:1px solid #b6c7d5;border-radius:6px;background:white;max-width:100%}
#visor{padding-bottom:10mm}#visor h1{font-size:24px}#visor b{color:#074f43}
@media screen and (max-width:690px){
html{font-size:14px}article,#visor{padding:22px 16px 65px;min-height:auto;margin:10px auto}header b{font-size:15px}header strong{text-align:right;font-size:10px}
h1{font-size:27px}.lead{font-size:15px}.cards{gap:5px}.cards section{padding:10px 6px}.cards strong{font-size:21px}.cards small{letter-spacing:0;font-size:10px}
aside{display:block}aside b{display:block;margin-bottom:6px}.pair,.bars{display:block}.pair>div+div{margin-top:15px}
.bar{grid-template-columns:1fr 71px 76px}.bar small{font-size:11px}footer{left:16px;right:16px;font-size:10px}nav{position:static}nav a{font-size:12px}code{overflow-wrap:anywhere}
}
@page{size:A4;margin:0}
@media print{html,body{background:#fff;print-color-adjust:exact;-webkit-print-color-adjust:exact}#visor,nav{display:none}article{min-height:0;height:296.5mm;margin:0;box-shadow:none;break-after:page}article:last-of-type{break-after:auto}.scroll{overflow:visible}a{text-decoration:none}}
"""
nav='<nav><a href="#p1">Resumen</a><a href="#visor">Comparar</a><a href="#p5">Estadísticas</a><a href="#p7">Ligas</a><a href="#p10">Modelos</a><a href="#p13">Entrenamiento</a><button onclick="print()">Imprimir</button></nav>'
visor='<section id="visor"><h1>Explorar la comparación</h1><label>Elige la muestra &nbsp; <select id="grupo">'+''.join('<option value="'+k+'">'+(months[meses.index(k)] if k in meses else k)+'</option>' for k in groups)+'</select></label><div id="tabla"></div></section>'
js="""
const meta=DATA,option=document.querySelector('#grupo'),area=document.querySelector('#tabla');
const fmt=(v,k=2)=>v.toLocaleString('es-PE',{minimumFractionDigits:k,maximumFractionDigits:k}).replace('.',',');
const pct=v=>fmt(v*100)+' %';
function render(){
const g=meta.series[option.value],m=g.modelos;
const table=(columns,rows)=>'<div class="scroll"><table><thead><tr>'+columns.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
area.innerHTML='<p><b>'+g.n+' partidos</b> entre '+g.desde+' y '+g.hasta+'</p>'+
table(['Modelo','Top 1','Top 3','1X2','Log 1X2'],m.map((r,j)=>[meta.modelos[j],...r.k.map(k=>k+' / '+pct(k/g.n)),fmt(r.metrics[1],4)]))+
'<h2>Estadísticas por equipo</h2>'+table(['Categoría','Aciertos H','Aciertos V2','MAE H','MAE V2'],meta.nombres.map((t,i)=>[t,...m.slice(0,2).map(r=>pct(r.exact[i]/(2*g.n))),...m.slice(0,2).map(r=>fmt(r.stats[1][i],3))]))+
'<p class="note">V2 mensual es la primera variante experimental. Los datos de las páginas impresas corresponden al total de la temporada desde J2.</p>';}
option.addEventListener('change',render);render();
""".replace('DATA',json.dumps(d,ensure_ascii=False))
body=''.join(pages[:1]+[visor]+pages[1:]).replace(' / &nbsp; NN',' / &nbsp; '+str(len(pages)))
out='<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LuckyGuy | Híbrido J2 y V2</title><style>'+css+'</style></head><body>'+nav+body+'<script>'+js+'</script></body></html>'
(HERE/'informe.html').write_text(out,encoding='utf8')
print(len(pages),'páginas',len(groups),'cortes')
