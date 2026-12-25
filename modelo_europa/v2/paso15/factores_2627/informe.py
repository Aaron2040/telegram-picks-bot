from datos_fc import *
from datetime import datetime,timezone
labels={'O':'Calidad de ocasiones','I':'Cambios en el once','D':'Bloqueos defensivos','P':'Portero y defensa','T':'Centros y estilo','F':'Carga de minutos','V':'Visitas UEFA','C':'Posiciones en disputa','M':'Diferencia con el mercado'}
desc={
'O':'Combina el xG por remate generado por el ataque y el admitido por el rival, con un valor de referencia equivalente a 30 tiros por lado.',
'I':'Compara los remates por 90 minutos de los jugadores que cambian entre el último once conocido y los titulares habituales de cinco partidos. Se requiere historial individual de 90 minutos. No se conocen las sustituciones futuras ni las bajas confirmadas de cada jornada.',
'D':'Combina la proporción de remates bloqueados al equipo atacante con la frecuencia con la que el adversario bloquea disparos.',
'P':'Mide el xG rival previo menos los goles imputables al último guardameta titular. Se comprueban minutos, tiros al arco, paradas y autogoles. Refleja en parte la defensa. Falta cobertura de xG posterior al tiro para aislar al portero.',
'T':'Combina centros acertados por 100 pases del atacante y los que el rival permite. Aproxima el juego por bandas. Faltan secuencias de presión y movimientos sin balón.',
'F':'Mide los minutos medios de liga del último once conocido en los 14 días anteriores. Faltan los minutos individuales de otras competiciones.',
'V':'Compara las visitas de Champions, Europa League y Conference League en los siete días anteriores. Se observaron 183 desplazamientos de 61 clubes. No mide kilómetros recorridos.',
'C':'Mide la proporción de clubes que se podrían adelantar por puntos con una victoria. Usa una clasificación reconstruida sin sanciones desde cinco encuentros. El desenlace del título, Europa y descenso queda para final de temporada.',
'M':'Compara la diferencia histórica de puntos esperados entre el consenso sin margen de al menos dos casas y V2 para ambos rivales. Solo usa cuotas de encuentros anteriores. Exige dos precedentes válidos por equipo.'}
d=read(HERE/'resultados.json')
verify()
assert list(labels)==list(d['estudios'])
assert [k for k,v in d['estudios'].items() if v['filtro']]==['M']
html=(HERE/'plantilla.html').read_text(encoding='utf8')
for tag,obj in [('__JSON__',d),('__LABELS__',labels),('__DESCS__',desc)]:
    html=html.replace(tag,json.dumps(obj,ensure_ascii=False).replace('<','\\u003c'))
(HERE/'Comparacion.html').write_text(html,encoding='utf8')
def dec(x):return ('%.6f'%x).replace('.',',')
lines=['| Factor | Pares | 1X2 | Top 1 | Top 3 | Log loss | RPS |','|---|---:|---:|---:|---:|---:|---:|','| V2 | 1320 | 727 | 125 | 370 | '+dec(d['referencia'][3])+' | '+dec(d['referencia'][4])+' |']
for k,x in d['estudios'].items():
    f=x['temporada']
    lines.append('| '+' | '.join([labels[k],str(x['n']),*[str(f[t]['despues']) for t in ['1X2','top1','top3']],dec(f['logloss']['fc']),dec(f['rps']['fc'])])+' |')
body='\n'.join(lines)
entry=HERE.parent/'experimentos.md'
title='#### FC.1 | Resultado cerrado'
if title not in entry.read_text(encoding='utf8'):
    with entry.open('a',encoding='utf8') as file:
        file.write('\n'+title+' | '+datetime.now(timezone.utc).isoformat()+'\n\n[Informe interactivo](factores_2627/Comparacion.html) y [métricas](factores_2627/resultados.json). La columna Pares cuenta partidos evaluables. Los aciertos y pérdidas de la tabla abarcan los 1.320 partidos con vuelta a V2 cuando falta señal.\n\n'+body+"""
        
O, I, D, P, T, F, V y C descartados en la primera etapa. M cumple el filtro numérico histórico con un top 3 adicional. En los 916 pares con M, top 3 de 261 a 262, 1X2 de 512 a 508, diferencia de log loss −0,000205 con IC del 95 % de −0,004871 a +0,004616. Ninguna señal supera a V2 en ambos objetivos. La mejora no está acreditada en jornadas nuevas. No se autoriza adopción ni se inicia registro paralelo. No repetir en este corte.

Los nueve ensayos quedan aislados con sus coeficientes, métricas y pronósticos de investigación en factores_2627. Once pruebas previas y auditoría de las 6.711 predicciones completadas. Revisión de integridad de 60 entradas, sin cambios en el registro, en V2 ni en la interfaz.
""")
print(body)
