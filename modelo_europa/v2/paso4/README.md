# V2 · Evaluación de los bloques combinados

[Abrir la comparación](resultados/informe.html) · [Validación de los once candidatos](resultados/validacion.csv) · [Detalle de los partidos](resultados/por_partido.csv)

## Qué se conserva

La selección se hizo antes de evaluar diciembre, por menor pérdida logarítmica del marcador en 4.297 partidos. También se informa el top 3, sin premiarlo en la función de coste. Solo se exporta [una V2 finalista](resultados/modelo_v2.json). El Híbrido se lee de la copia. Los perfiles anteriores, el bot y la Mini App quedan intactos. La selección experimental no cambia la interfaz de Telegram.

Ganó la V2 base con remates a puerta, con una pérdida de 2,94663 y 1.361 aciertos en validación. En los 1.159 partidos del tramo actual de esa validación obtuvo la mejor pérdida, 3,06389. Para diciembre se fijaron los coeficientes entrenados con 10.752 encuentros hasta el 30 de noviembre. Los resultados anteriores a cada jornada actualizan la forma.

En el recorrido desde J2, la columna V2 usa la selección que ya podía hacerse en cada corte. En julio, agosto y septiembre fue la combinación de xG, remates y posesión. Desde octubre se eligieron remates. Esto evita aplicar el ganador de noviembre a fechas anteriores. El informe destaca por separado las dos pruebas solicitadas con composición constante. Las columnas del CSV indican el código de cada corte.

| Muestra | Referencia | Selección temporal | xG y remates | Completa |
| --- | ---: | ---: | ---: | ---: |
| Híbrido habitual, 92 partidos | 29 | 26 | 28 | 24 |
| Híbrido J2, 251 partidos de diciembre | 59 | 69 | 73 | 69 |
| Híbrido J2, 1.320 partidos | 353 | 359 | 358 | 354 |

Los recuentos son aciertos en el top 3. Las muestras se solapan. Las diferencias se estiman con 10.000 remuestreos pareados por fecha. Diciembre se había consultado en fases anteriores y se han explorado múltiples combinaciones. Los intervalos individuales son exploratorios. En diciembre el margen de la combinación de xG y remates frente al Híbrido J2 fue +5,58 puntos porcentuales, con intervalo individual del 95 % de +1,29 a +9,52. Desde J2 fue +0,38 puntos, de −1,63 a +2,52. Frente al Híbrido habitual fue −1,09 puntos, de −5,19 a +12,12. La ventaja de diciembre no se sostiene con claridad en las otras muestras.

## Cómo se entrenó

- B representa las cinco variables de la base Poisson regularizada. X y T son los dos pares de variables de xG y remates a puerta de la fase 3. Cada ventana se elige con cortes anteriores. Antes de tener validación se usan 20 partidos con ajuste por rival y localía. El ajuste final de las señales X y T utiliza hasta 40 partidos.
- F añade dos razones de conversión suavizadas. Se comparan los goles propios con los xG y con los remates dirigidos a portería. Se descuentan 148 autogoles de la temporada actual. Se requieren registros explícitos de autogoles. El histórico sin desglose no se da por limpio.
- K usa la tasa de paradas del portero rival más probable según la frecuencia de titularidad en los cinco encuentros anteriores, con desempate por aparición más reciente. Se descartan actuaciones ambiguas, con cambios de portero o cifras que no concuerdan con el equipo y los tiros a puerta recibidos. Se suaviza hacia 70 % con 35 remates equivalentes. La variable no distingue la dificultad de cada intervención. Solo 42 partidos tienen xG de remates a puerta para ambos equipos.
- P aporta la posesión propia y la rival suavizadas hacia el 50 %. F, K y P usan hasta 20 observaciones previas, ponderadas por fecha y orden. Cuando una señal falta se neutraliza su aportación en el diseño centrado.
- F y K tienen menor historial que X, T y P. La información individual verificada de porteros y autogoles se limita a la temporada actual. En los 92 partidos del Híbrido se encontraron 75 con al menos cinco registros por equipo para cada bloque adicional. La combinación acertó 24 de esos 75, la completa 22 y el Híbrido 25.
- Se consideraron exclusivamente encuentros anteriores de la misma liga, excluyendo jornadas iguales o posteriores dentro de la temporada. Para los xG actuales se exige fecha de entrega anterior al pronóstico. La publicación original de los demás campos no siempre consta y se supone disponibilidad al día siguiente del partido. Pueden existir revisiones históricas.

## Reproducción

Se requieren las copias de datos y código de los pasos anteriores y el entorno Python 3.12 del proyecto con NumPy. Desde esta carpeta ejecutar en orden los siguientes comandos.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = "1"
python combinacion.py
python estabilidad.py
python test_combinacion.py
python informe_local.py
```

[Fuentes](../FUENTES_V2.md) · [Intervalos](resultados/comparacion.json) · [Estabilidad por fechas y ligas](resultados/estabilidad.json) · [Pronósticos por corte](resultados/pronosticos.json) · [Pruebas](resultados/pruebas.txt)
