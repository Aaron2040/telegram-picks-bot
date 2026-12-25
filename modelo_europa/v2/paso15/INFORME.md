# LuckyGuy | Control de V2 combinada

Corte del proyecto del 24 de diciembre de 2026. Diez ligas y resultados hasta el 22 de diciembre. Reconstrucción histórica y seguimiento prospectivo separados. No se han reentrenado los modelos base ni se han buscado otras variantes.

## Resumen de decisiones

| Fase | Decisión | Evidencia |
|---|---|---|
| 0 | Registro privado activo | 120 pendientes, sin duplicados al repetir. Cada fila base conserva Híbrido J2 y V2 original. Se congeló también el Híbrido habitual en su propia columna. |
| 1 | Cuotas activas solo para el administrador | 380 capturas de 20 partidos de la Premier. Formulario manual para los partidos elegibles. No hay partidos evaluables con cuotas todavía. |
| 2 | Temperatura 0,8 activa | Desde noviembre, pérdida 1X2 de 0,970408 a 0,966960 y RPS de 0,198529 a 0,196944. Ningún cambio de favorito. |
| 3 | Confianza activa | La clase usa la probabilidad original de V2. El histórico termina antes de la fecha del encuentro. |
| 4 | Factor de goles desactivado | La devianza por equipo subió de 1,16766 a 1,17032 a pesar de sumar dos aciertos en el top 3. |
| 5 | Matriz activa solo para las escenas | El log loss del marcador mejoró de 3,06916 a 3,06320. El top 1 bajó de 60 a 56 y el top 3 de 161 a 160. El panel conserva los cinco marcadores de V2. |

## Mismos partidos y mismo corte

| Desde | Versión | N | 1X2 | Top 1 | Top 3 | Log loss 1X2 | RPS | Log loss marcador |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 01/11/26 | V2 original | 557 | 305 | 60 | 161 | 0,970408 | 0,198529 | 3,069160 |
| 01/11/26 | V2 activa | 557 | 305 | 60 | 161 | 0,966960 | 0,196944 | 3,069160 |
| Jornada 2 | V2 original | 1.320 | 727 | 125 | 370 | 0,972760 | 0,200163 | 3,086100 |
| Jornada 2 | V2 activa | 1.320 | 727 | 125 | 370 | 0,968361 | 0,198377 | 3,086100 |

La ganancia se observa en la calidad de las probabilidades. Los recuentos de aciertos son iguales. Los 557 encuentros están incluidos en los 1.320. Las decisiones se contrastaron con las condiciones solicitadas en el corte de noviembre. Estas cifras no son una medición prospectiva.

## Factor de goles, prueba cronológica

Se acumulan los goles observados y esperados originales de cada liga desde J2. Primero se pronostican todos los partidos de una fecha y solo después se incorporan sus resultados. El factor de cada liga es la razón de ambas sumas tras añadir 150 a cada una. Se limita a 0,95–1,12. El 1X2 se estima por separado y en esta prueba conserva el mismo signo.

| Liga | N | Devianza antes | Después | Top 3 antes | Después | 1X2 antes y después |
|---|---:|---:|---:|---:|---:|---:|
| Bundesliga | 56 | 1,20513 | 1,20372 | 15 | 15 | 34 |
| Bélgica | 50 | 1,12042 | 1,10968 | 11 | 11 | 27 |
| Eredivisie | 56 | 1,39157 | 1,41065 | 11 | 14 | 29 |
| LaLiga | 68 | 1,21271 | 1,21034 | 24 | 25 | 37 |
| Ligue 1 | 50 | 1,07941 | 1,08746 | 17 | 17 | 26 |
| Premier League | 72 | 1,11545 | 1,12057 | 21 | 19 | 34 |
| Primeira Liga | 50 | 0,95811 | 0,96015 | 19 | 19 | 28 |
| Serie A | 67 | 1,20195 | 1,20556 | 17 | 18 | 35 |
| Superliga | 29 | 1,27791 | 1,28266 | 8 | 8 | 16 |
| Süper Lig | 59 | 1,13066 | 1,12959 | 18 | 17 | 39 |
| Total | 557 | 1,16766 | 1,17032 | 161 | 163 | 305 |

## Seguimiento y cuotas

- Las entradas se añaden bajo bloqueo a un registro local privado. Las columnas se reconstruyen por identidad única, sin editar la base. Las variantes de goles y matriz quedan como ensayos. En un aplazamiento o cambio de identidad no se traslada automáticamente una captura al nuevo encuentro.
- La hora de inicio se convierte a UTC según la [convención de Open Matchday](https://raw.githubusercontent.com/oladeeayo/open-matchday/master/DATA_DICTIONARY.md). Los precios se toman de los archivos de [Open Matchday](https://github.com/oladeeayo/open-matchday) por casa, identificador de partido, evento, hora de inicio y actualización. La hora de la fuente es la del lote de cuotas. En captura manual se introduce la hora local.
- La captura se cierra a las 00:00 UTC de la fecha del partido. Se excluye también el propio día en la generación de pronósticos. El registro comprueba la hora tanto de la observación como de la escritura. Los partidos sin previa congelada no admiten registro retrospectivo de cuotas.
- En la Mini App, abrir «Cuotas 1X2». Los precios sin margen normalizan los tres inversos. El EV de cada signo es su probabilidad congelada multiplicada por la cuota, menos uno. Cada casa conserva su propia terna. El registro no modifica las capturas anteriores.
- Al llegar los resultados se puntúa la primera captura válida registrada por encuentro y se comparan las mismas observaciones para modelo y mercado. Se simula una unidad por signo con EV estrictamente superior al 5 %. Si el partido no tiene resultado o cuota se excluye. Es una simulación en papel, sin dinero real. Las métricas vacías indican falta de muestra.
- La confianza se asigna con la probabilidad máxima sin calibrar. Alta desde el 60 %, media desde el 50 % hasta menos del 60 %, baja por debajo. Para cada partido se calcula la frecuencia histórica de su nivel hasta el día anterior. El porcentaje de aciertos por sí solo no determina rentabilidad.

## Reproducibilidad

Desde la raíz del proyecto, usando el intérprete de la aplicación y sus dependencias instaladas.

```powershell
python -m unittest modelo_europa.v2.paso15.test_fases
python -m unittest discover -s tests -p "test*lab*.py"
python -m modelo_europa.v2.paso15.proceso --cuotas
python -m modelo_europa.v2.paso15.muestra_ui
node modelo_europa/v2/paso15/probar.cjs
```

El último comando requiere Playwright y Edge. La prueba usa una cuenta simulada, dos encuentros del corte y una copia temporal para la escritura. La renovación del servidor solicita el registro y las cuotas después de la actualización del calendario. El comando de proceso solo consulta cuotas externas con la opción indicada. La ejecución sin esa opción funciona con datos locales. La evaluación de 1.320 partidos corresponde al corte congelado y requiere conservar los archivos originales de ese corte.

Los interruptores en [config.json](config.json) permiten desactivar por separado registro, cuotas, calibración, confianza, factor de goles, muestreo de simulación y clasificación de marcadores. Los dos cambios rechazados, goles y top3, quedan en falso. Para volver a la presentación de V2 original se desactivan calibrar, confianza y simulacion. Los cambios de configuración no borran el historial.

## Archivos de la entrega

- Fase 0. `registro.py`, `config.json`, `__init__.py`, `.gitignore`, `test_fases.py` y registro privado.
- Fase 1. `cuotas.py`, `tools/admin_lab.py`, `tools/live_preview.py`, `webapp/lab/index.html`, `webapp/lab/app.js`, `webapp/lab/app.css`, configuración y pruebas.
- Fases 2 a 5. `capas.py`, `evaluar.py`, `tools/lab_v2.py`, panel, configuración, pruebas y registros anexos.
- Fase 6. `proceso.py`, `muestra_ui.py`, `probar.cjs`, `test_fases.py`, integración del servidor y este informe.
- [Comparación final](resultados/comparacion.csv), [detalle por liga](resultados/goles_por_liga.csv), [probabilidades por partido](resultados/calibracion.csv) y [simulación en papel](resultados/papel.csv).
