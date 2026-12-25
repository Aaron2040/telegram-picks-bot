"""Informe de la comparación fijada, a partir de los resultados ya calculados."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
out=json.loads((HERE/'resultado.json').read_bytes())
main=out['comunes']
recent=out['recientes']
def fmt(x,n=5):
    return f'{x:.{n}f}'.replace('.',',')
def hits(group,name,key):
    n=group['aciertos'][name].get(key)
    if n is None:return '—'
    return f"{n} ({fmt(100*n/group['n'],2)} %)"
def row(g,m,label):
    v=g['metricas'][m]
    ll=fmt(v['ll_goles'][0]) if 'll_goles' in v else '—'
    return f"| {label} | {hits(g,m,'acierto')} | {hits(g,m,'top1')} | {hits(g,m,'top3')} | {fmt(v['ll'][0])} | {fmt(v['rps'][0])} | {ll} |"
def table(g):
    return ['| Referencia | Aciertos 1X2 | Top 1 | Top 3 | Log loss 1X2 | RPS | Log loss marcador |',
            '|---|---:|---:|---:|---:|---:|---:|',
            *[row(g,m,l) for m,l in [('V2','V2 activa'),('Mercado','Mercado sin margen'),('Mezcla','80 % V2 + 20 % mercado, con proyección'),('Control','Matriz de simulación V2 sin mercado')]]]
def diff(group,arm,k,label):
    a,lo,hi=group['metricas'][arm][k]
    rate=k in ('acierto','top1','top3')
    def val(x):
        return fmt(x*100,3)+' pp' if rate else fmt(x,6)
    return f'| {label} | {val(a)} | {val(lo)} a {val(hi)} |'
def delta(g):
    return [diff(g,'Mezcla-V2',k,l) for k,l in [('acierto','Acierto 1X2'),('ll','Log loss 1X2'),('rps','RPS'),('top1','Primer marcador'),('top3','Top 3 con proyección'),('ll_goles','Log loss de marcador')]]
report=[
'# V2 activa y cuotas de 2026/27 | Desde la jornada 2','',
'**Recomiendo mantener la V2 activa.** La mezcla asignó mejores probabilidades a los signos que finalmente ocurrieron, pero perdió un acierto 1X2. El top 3 proyectado ganó un partido frente a la lista de la Mini App. Al aislar el efecto de las cuotas, perdió uno frente a la matriz de simulación que V2 ya utiliza.','',
'## Muestra comparable','',
'Se reprodujeron los 1.320 partidos históricos de la V2 activa con 727 aciertos 1X2, 125 de primer marcador y 370 de top 3. La comparación siguiente usa exclusivamente los **1.223 partidos emparejados** de nueve ligas en 80 fechas entre el 14 de agosto y el 22 de diciembre de 2026. Los 97 restantes se excluyen de todos los métodos.','',
*table(main),'',
'El mercado 1X2 solo proporciona probabilidades de victoria local, empate y victoria visitante. El marcador exacto se calcula con las tasas de goles de V2. En las tres columnas de pérdida conviene el valor más bajo.','',
'## Cuánto cambia el pronóstico','',
'Con la receta A original solo cambia el 1X2. Los marcadores permanecerían en 342 aciertos. La columna de top 3 para la mezcla mide la extensión solicitada al trasladar el 1X2 combinado a la matriz de marcadores.','',
'- **1X2.** Se rescataron 9 partidos que V2 falló y se perdieron 10 que V2 acertó. Frente al mercado, la mezcla acertó 6 signos más, aunque el mercado solo tuvo una pérdida media menor.',
'- **Marcadores.** Frente a la lista de V2, la proyección acertó 25 casos nuevos y perdió 24 correctos. Frente al control con la misma proyección y sin cuotas, ganó 9 y perdió 10.',
'- **Tramo reciente.** Desde noviembre la mezcla acertó un signo más y cuatro top 3 menos en 527 partidos. Es un subconjunto de la muestra anterior.','',
'### Diferencias emparejadas de la mezcla frente a V2','',
'Intervalos percentiles del 95 % con 10.000 remuestreos de fechas completas, semilla 2627. Cada réplica conserva juntos los partidos y los pronósticos enfrentados del mismo día. Para aciertos, los valores positivos favorecen a la mezcla. Para pérdidas, los negativos la favorecen. Los puntos porcentuales se indican con pp.','',
'| Métrica | Diferencia | IC 95 % |','|---|---:|---:|',*delta(main),
diff(main,'Mezcla-Control','top3','Top 3 frente al control de simulación'),
diff(main,'Mezcla-Mercado','ll','Log loss 1X2 frente al mercado'),
diff(main,'Mezcla-Mercado','acierto','Acierto 1X2 frente al mercado'),'',
'Los intervalos de pérdida 1X2 y RPS frente a la activa están por debajo de cero. Los intervalos de acierto 1X2 y top 3 abarcan tanto ganancias como pérdidas. El cambio de log loss de marcador incluye el efecto de alinear la matriz.','',
'## Desde el 1 de noviembre','',*table(recent),'',
'## Aciertos por liga','',
'| Liga | Partidos | 1X2 V2 | 1X2 mercado | 1X2 mezcla | Top 3 V2 | Top 3 control | Top 3 mezcla |',
'|---|---:|---:|---:|---:|---:|---:|---:|']
for league,g in out['ligas'].items():
    a=g['aciertos']
    nums=[g['n']]+[a[k]['acierto'] for k in ('V2','Mercado','Mezcla')]+[a[k]['top3'] for k in ('V2','Control','Mezcla')]
    report.append(f'| {league} | '+' | '.join(map(str,nums))+' |')
report+=['',
'## Método y límites','',
'1. La referencia es la V2 combinada de la Mini App. Conserva el 1X2 con UEFA y temperatura 0,8 y los marcadores archivados. Se verificó que cada pronóstico usara un corte anterior o igual a la fecha de juego y datos estrictamente anteriores al corte.',
'2. Se tomaron las ternas de [Football-Data](https://www.football-data.co.uk/data.php) identificadas como previas al cierre en su [diccionario de columnas](https://www.football-data.co.uk/notes.txt). Se excluyeron cierres, promedios, máximos y bolsas de apuestas. Se eliminó el margen de cada casa normalizando las inversas de las cuotas. Después se calculó la mediana por signo y se normalizó la terna. Hubo seis casas en 1.216 partidos, cinco en otros cinco y cuatro en dos.',
'3. Se aplicó el peso de A fijado en [experimentos.md](../experimentos.md) antes del cálculo. Para probar el top 3 se reescaló por separado la masa de victoria local, empate y victoria visitante a las probabilidades combinadas. Cada marcador conservó su proporción relativa dentro de su signo. El control usa la matriz que ya utiliza la simulación de V2 con el 1X2 activo, sin cuotas.',
'4. Para [Dinamarca](https://www.football-data.co.uk/denmark.php) solo había cierres en el CSV. Se excluyeron sus 96 encuentros desde J2. El Rayo Vallecano contra Athletic Club figura el 10 de octubre en el CSV y el [9 de diciembre en LaLiga](https://www.laliga.com/partido/temporada-2026-2027-laliga-ea-sports-rayo-vallecano-athletic-club-8). Se excluyó por la fecha de las cuotas sin reconciliar.',
'5. Los precios no llevan una hora individual verificable. Ninguno de los partidos comparados pertenece todavía a la muestra nueva registrada con anticipación. Esta revisión retrospectiva sirve para filtrar hipótesis. La aprobación requiere pronósticos y cuotas observados antes de cada encuentro bajo el protocolo del proyecto. No se activó ningún cambio.','',
'[Desglose por partido](partidos.csv) | [Exclusiones](excluidos.csv) | [Métricas e intervalos](resultado.json) | [Código](comparar.py) | [Pruebas](comprobar.py)']
(HERE/'INFORME.md').write_text('\n'.join(report)+'\n',encoding='utf8')
