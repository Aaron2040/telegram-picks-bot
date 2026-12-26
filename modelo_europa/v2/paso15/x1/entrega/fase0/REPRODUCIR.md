# Reproducción de la fase 0

Se requiere Python 3.10 o posterior con la biblioteca estándar. Ejecutar desde la raíz del proyecto en la copia local que conserva los insumos del corte.

```powershell
python -B modelo_europa/v2/paso15/x1/inventario.py
python -B -m unittest discover -s modelo_europa/v2/paso15/x1 -p "test_*.py" -v
```

El primer comando escribe en `x1/revision_local/`, excluido del repositorio. Se puede indicar otro destino de revisión con `--salida`. El segundo compara el desglose completo y las huellas de origen contra la entrega congelada. En un clon sin los ficheros locales se omite la prueba de reproducción íntegra. Las demás pruebas no requieren los archivos originales.

## Insumos locales

Rutas relativas a `modelo_europa/`. Las huellas SHA-256 de los archivos utilizados se incluyen en el resumen. Una huella identifica la revisión del archivo completo. Los cómputos usan exclusivamente los campos deportivos proyectados en `fuentes.py`.

- `datos/footballdata/` para los resultados históricos y `v2/paso15/historicos/` para alias y revisión de discrepancias. Las copias de liga de Football-Data 2026/27 ya existentes se identifican como `Football-Data/2627/` en el manifiesto. En ellas se comprueban identidad, marcador y presencia del árbitro.
- `v2/fuentes/xgmind.csv` para el cruce de posesión. Se leen constantes de liga y equipo de `fuentes_recientes.py` y `actual.py` por análisis de sintaxis, sin ejecutar esos módulos.
- `salida/temporada_2627.json` para la identidad de los finalizados, jornada, matriz de hechos observados y banderas de conflicto. Se excluyen todos los pronósticos. `datos/openmatchday_2627/` para las actas de jugadores.
- `v2/disponibilidad.csv` para la fuente y las fechas de los partes. En `v2/paso8/resultados/` se revisan `reemplazos.csv` para los partes nominativos y `posesion_y_saques.csv` únicamente para los datos reales y el cruce de identidad.

## Interpretación

El CSV incluye 2.090 filas agregadas. Hay cinco muestras, diez ligas y su total, y 38 indicadores por grupo de partidos. Los campos de tipo `acta` sirven solo de contraste temporal. Los campos `factor` se calculan antes de incorporar cada encuentro al historial. Los de tipo `objetivo` cuentan etiquetas finales observadas. No sumar la muestra J2+ a la temporada íntegra.

El JSON conserva recuentos, denominadores, porcentajes y mínimos por campo. Los umbrales numéricos se calculan antes de la revisión de permisos, definiciones y soporte de eventos raros. La ejecución se detiene si cambia el tamaño de las muestras o falla la identidad. Una revisión posterior de los mismos archivos puede modificar las huellas sin alterar los recuentos. Revisar las diferencias antes de publicar otra versión. Esta fase no requiere red, tareas de Windows, credenciales ni una base de datos.
