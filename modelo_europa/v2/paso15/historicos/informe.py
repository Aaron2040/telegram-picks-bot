"""Compone el informe a partir de la evaluación cerrada, sin recalcularla."""
import csv
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent
obj=json.loads((BASE/'evaluacion.json').read_bytes())
test=obj['test']
n=test['n']
params=obj['pesos']
dates=obj['desarrollo']
labels={'V2r':'V2 reducida','Mercado':'Mercado previo','H1':'Mezcla H1','V2r_remates':'V2 reducida con remates históricos','H2':'Mezcla H2','Cierre':'Referencia de cierre'}
def fmt(x,k=5):
    return f'{x:.{k}f}'.replace('.',',')
def pct(a,b=1):
    return fmt(a/b*100,2)+' %'
def interval(arr):
    return f'{fmt(arr[0])} [{fmt(arr[1])} a {fmt(arr[2])}]'
def items(name):
    with (BASE/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=';'))

parts=[]
def put(*args):
    parts.extend(args)
put('# LuckyGuy | Pruebas históricas H1 y H2','',
    f"Evaluación cerrada en UTC el {obj['utc'][:10]} a las {obj['utc'][11:19]}. El registro de experimentos conserva las reglas, los filtros y las huellas del código. La V2 activa, R1 y la Mini App se mantienen sin cambios.",'',
    '## Decisión','',
    'El experimento mide el núcleo nacional reducido. Faltan las previsiones históricas del Híbrido J2 y los ajustes UEFA de aquellas campañas. Las conclusiones no se trasladan directamente a la V2 combinada. El código del proyecto indica que algunos parámetros del núcleo se eligieron en 2025/26 y otros después. La evaluación es retrospectiva, aunque el peso de mercado se fijó con temporadas anteriores.','',
    '## Selección de pesos','',
    f"Se usaron {dates['2023']} partidos de 2023/24 y {dates['2024']} de 2024/25. Se eligió el peso de mercado que minimizó la pérdida logarítmica media en esos partidos con una cuadrícula de 0 a 100 % en pasos de un punto. Ambos pesos se bloquearon antes de puntuar 2025/26.",'',
    '| Rama | Motor | Mercado | Log loss motor | Log loss mercado | Log loss mezcla |',
    '|---|---:|---:|---:|---:|---:|')
for name,p in params.items():
    put(f"| {name} | {pct(1-p['peso'])} | {pct(p['peso'])} | {fmt(p['sin_mercado'])} | {fmt(p['mercado'])} | {fmt(p['perdida'])} |")
put('','## Prueba única de 2025/26','',
    f"Comparación en {n} partidos de nueve ligas y {test['fechas']} fechas entre el {test['primera']} y el {test['ultima']}. Valores menores son mejores para las dos pérdidas. Entre corchetes figuran los intervalos del 95 % con 5.000 remuestreos por fechas completas. La columna de acierto cuenta el signo 1X2 con mayor probabilidad.",'',
    '| Método | Aciertos 1X2 | Log loss e IC 95 % | RPS e IC 95 % |',
    '|---|---:|---:|---:|')
for k,l in labels.items():
    m=test['metricas'][k]
    c=test['aciertos1x2'][k]
    put(f"| {l} | {c} ({pct(c,n)}) | {interval(m['ll'])} | {interval(m['rps'])} |")
put('','### Diferencias emparejadas','',
    'La resta es el primer método menos el segundo. Un intervalo que incluye cero no permite confirmar una ventaja al nivel fijado.','',
    '| Métodos | Δ log loss e IC 95 % | Δ RPS e IC 95 % |','|---|---:|---:|')
for k,m in test['metricas'].items():
    if '-' not in k:continue
    a,b=k.split('-')
    put(f"| {labels[a]} menos {labels[b].lower()} | {interval(m['ll'])} | {interval(m['rps'])} |")
put('','### Marcador exacto','',
    'La mezcla es solo para 1X2. Las cuotas de tres signos no identifican un marcador exacto. Se evalúan los motores Poisson sin asignar un top 3 artificial al mercado.','',
    '| Modelo | Top 1 | Top 3 |','|---|---:|---:|')
for k,(a,b) in test['marcadores'].items():
    put(f'| {labels[k]} | {a} ({pct(a,n)}) | {b} ({pct(b,n)}) |')
d=test['cobertura']['V2r_remates-V2r']['top3']
put('',f"El cambio del top 3 al añadir los remates históricos fue de {fmt(100*d[0],2)} puntos porcentuales, con IC del 95 % de {fmt(100*d[1],2)} a {fmt(100*d[2],2)}.",'',
    '## Desglose del bloque de prueba','',
    'Cada celda muestra log loss y RPS, separados por una barra. [Las métricas completas por liga](evaluacion.json) incluyen intervalos y aciertos.','',
    '| Liga | Partidos | V2 reducida | Mercado previo | H1 | Motor con históricos | H2 | Cierre |',
    '|---|---:|---:|---:|---:|---:|---:|---:|')
for l,row in obj['ligas'].items():
    put(f"| {l} | {row['n']} | "+' | '.join(fmt(row['metricas'][k]['ll'][0],4)+' / '+fmt(row['metricas'][k]['rps'][0],4) for k in labels)+' |')
DECISION="**Mantener la V2 activa.** El mercado previo acertó 1.536 signos frente a 1.496 del núcleo reducido. La diferencia de log loss a favor del mercado fue de 0,01728, con intervalo del 95 % de 0,01157 a 0,02302. H1 y H2 eligieron el 100 % de mercado en desarrollo, así que reproducen ese referente. Ninguna mezcla aporta una ventaja sobre él. El cierre, evaluado aparte, consiguió ocho aciertos más que el consenso previo, pero la diferencia en pérdida no quedó confirmada.\n\nAl añadir remates históricos al motor, el primer marcador pasó de 376 a 386 aciertos y el top 3 de 954 a 947. La pequeña reducción de log loss del motor incluye cero en su intervalo y el top 3 pierde siete aciertos. H2 no supera el filtro. El efecto del historial de remates en la mezcla es exactamente cero porque el peso del motor quedó en cero."
put('','## Datos y equipos','',
    'Los remates requieren totales y tiros a puerta de ambos equipos. La columna previa exige las cuotas 1X2 completas de al menos dos casas. La columna cierre indica que hay una terna de cierre de una casa o del promedio publicado. Para comparar el mercado de cierre con la prueba se exigieron también dos casas.','',
    '| Liga | Partidos | Remates | Árbitro | Consenso previo | Cierre disponible | Bet365 previo | Bet365 cierre |',
    '|---|---:|---:|---:|---:|---:|---:|---:|')
rows=items('cobertura.csv')
totals=[x for x in rows if x['temporada']=='Todas']
cols=('partidos','shots','ref','pre','close1','b365','b365c')
for x in totals:
    put('| '+x['liga']+' | '+' | '.join(x[k] for k in cols)+' |')
put('| **Total** | '+' | '.join(str(sum(int(x[k]) for x in totals)) for k in cols)+' |','',
    'Las 224 combinaciones de liga y nombre de Football-Data tienen correspondencia en el proyecto, 105 directas y 119 mediante alias. Solo el historial local contiene a Lommel SK (Bélgica). Hay 46 filas sin cruce exacto de fecha y equipos y dos conflictos de marcador. Se conservaron las identidades del proveedor en el ensayo independiente. Las diferencias de cobertura no se usaron para rellenar valores.','',
    'Los cuatro partidos sin remates de las ligas evaluables se excluyeron antes de seleccionar los pesos. Entre ellos están Antwerp contra Beerschot y Union Berlin contra Bochum, los dos marcadores en conflicto. Dinamarca aporta 577 partidos con datos de cierre, sin una serie de cuotas previas comparable.','',
    '[Cobertura por temporada](cobertura.csv) | [Correspondencias](equipos.csv) | [Partidos a revisar](revision.csv)','',
    '## Cómo interpretar las fuentes','',
    'Los [archivos de Football-Data](https://www.football-data.co.uk/data.php) se descargaron para la investigación autorizada por el titular. El proveedor limita el uso gratuito a particulares y excluye productos de entrenamiento automatizado. Se deja constancia de la autorización adicional declarada por el usuario. No se incorporaron los CSV al bot ni se redistribuyeron.','',
    'Según el [diccionario del proveedor](https://www.football-data.co.uk/notes.txt), los precios sin C son anteriores al cierre. No se certifica el primer precio de apertura ni la hora efectiva por partido. Se usan como una referencia prepartido retrospectiva. El cierre solo sirve de contraste. Al quitar el margen se normalizan los inversos de las tres cuotas de cada casa. Después se obtiene la mediana por signo y se vuelve a normalizar. Se excluyen máximos, promedios, intercambios y Pinnacle.','',
    'H1 usa goles históricos y remates de la temporada en curso. H2 incorpora también los remates de las temporadas anteriores. Ambos ajustan el núcleo sobre fechas estrictamente anteriores, con semivida de 365 días, penalización 12, prior de 0,1, ventana de 1.100 días, peso de remates del 50 % y temperatura 0,8. La distribución de goles se calcula directamente. Los datos comienzan en 2023/24, sin precarga de 2022/23. Se exigen 30 partidos anteriores de la liga y una aparición previa de cada equipo esa temporada. Los CSV carecen del número de jornada. El corte cronológico puede por ello incluir partidos de días anteriores de la misma jornada.','',
    '## Reproducibilidad','',
    'La selección y la evaluación tienen cierres independientes. Los archivos del experimento se guardan fuera de los paneles activos. El programa rechaza un segundo uso del bloque reservado y valida las huellas del código y de las entradas antes de evaluar. El informe se genera desde los resultados sellados y no vuelve a puntuar partidos.','',
    '[Protocolo y resultados](../experimentos.md) | [Código de evaluación](estudio.py) | [Pruebas](comprobar.py)')
parts.insert(parts.index('## Decisión')+2,DECISION+'\n')
(BASE/'INFORME.md').write_text('\n'.join(parts)+'\n',encoding='utf8')
