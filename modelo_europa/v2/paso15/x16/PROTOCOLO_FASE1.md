# X16 · Fase 1 · Protocolo propuesto para las cuotas prepartido

**Estado pendiente de aprobación.** Documento de diseño. No se han solicitado precios, creado capturas, automatizaciones ni sellos. V2 y M1 permanecen intactos. El objetivo es medir qué precios se podían observar antes de cada partido y qué cambió al acercarse el inicio.

## 1. Alcance y prioridad

Las diez primeras divisiones de Inglaterra, España, Italia, Alemania, Francia, Países Bajos, Portugal, Bélgica, Turquía y Dinamarca. Solo The Odds API, región EU, cuotas decimales de tiempo reglamentario. El 1X2 tiene prioridad. Para goles se exige más y menos **exactamente en 2,5**. Se excluyen mercados en vivo, líneas alternativas, córners, tarjetas, históricos de pago y otras regiones.

En la [fase 0](README.md) hubo 126 partidos con 1X2 y 114 con 2,5. Dinamarca figuró sin partidos. Mantenerla en el calendario y esperar a que tenga eventos. Una liga sin oferta sigue en el denominador del informe si tiene partidos oficiales.

## 2. Presupuesto mensual de la cuenta

El [plan gratuito](https://the-odds-api.com/) incluye 500 créditos al mes. Según la [guía de la API](https://the-odds-api.com/liveapi/guides/v4/), consultar los eventos de una liga no consume créditos. Pedir precios para una región cuesta un crédito por mercado solicitado, aunque se pidan varios encuentros de esa liga. El proveedor no cobra si no devuelve eventos. Presupuestar siempre el máximo antes de consultar.

| Destino | Créditos | Regla |
|---|---:|---|
| Plan ordinario | Hasta 450 | Primero 1X2, después pares completos de 2,5 |
| Incidencias | 30 | Solo cambios de horario y recuperación de peticiones fallidas dentro de ventana |
| Margen protegido | 20 | No consumir |
| Límite absoluto de X16 por mes | 480 | Nunca comprar créditos ni cambiar de plan |

Los 500 son de la cuenta. Si el saldo confirmado es S y X16 ya gastó o reservó G en el ciclo, quedan como máximo el menor entre 480 − G y S − 20, con suelo cero. Para el plan ordinario respetar también el límite de 450 y reservar el saldo de incidencias aún sin usar. No descontar dos veces una llamada ya conciliada. Con los 471 créditos que quedaron al terminar la fase 0 y sin otras reservas serían **421 ordinarios** en ese mismo ciclo. Es un ejemplo, no una lectura actual del saldo.

Comprobar el reinicio del primer día del mes con las cabeceras del proveedor. Presupuestar cada lectura en el mes en que se ejecuta, incluso si el partido es del siguiente. Mantener los compromisos de cierre del mes siguiente. Si no se puede verificar el saldo, detener consultas de pago. Antes de enviar, reservar el coste bajo exclusión mutua. Después, conciliar `x-requests-last`, `x-requests-used` y `x-requests-remaining`. Ante un tiempo de espera agotado, mantener el cargo máximo hasta conciliar. Un error de clave, límite o coste inesperado detiene el proceso. Los créditos sobrantes no justifican añadir mercados.

## 3. Cuándo consultar

**T** es el inicio oficial previsto, convertido a UTC. Usar el calendario del proyecto y contrastar con `/events` por liga al preparar el plan, el día de juego y antes del cierre. Consultar la oferta solo con identidad y hora concordantes. Agrupar por liga y hora, aunque coincidan distintas jornadas. Una llamada de precios de la misma liga puede cumplir dos funciones para partidos diferentes.

| Lectura | Objetivo | Recepción válida |
|---|---|---|
| Previa P | T menos 24 horas | Entre 36 y 12 horas antes, inclusive |
| Cierre observado C | T menos 5 minutos | Entre 10 y 2 minutos antes, inclusive |

1. Marcar una consulta de cierre por cada hora distinta de inicio dentro de una liga. Si hay varios partidos simultáneos, compartir consulta.
2. Si un cierre ya planificado cae en la ventana previa de otro partido de esa liga, incluir también su identificador en la misma consulta. Elegir el horario más cercano a T menos 24 h, con desempate por el más temprano.
3. Para los partidos sin previa, tomar el inicio más temprano pendiente y agrupar los que comienzan hasta 24 h después dentro de la liga. Consultar en la hora más cercana a T menos 24 h del primero que esté en la intersección de todas las ventanas. Repetir hasta cubrir los restantes.
4. Ejemplo en UTC. Un cierre del sábado a las 14:55 para un partido a las 15:00 sirve de previa para el domingo a las 15:00 de la misma liga. El domingo se vuelve a consultar a las 14:55. Para ambos partidos se necesitan tres consultas en vez de cuatro, contando la previa del sábado.
5. Usar `/odds` por liga con todos los identificadores necesarios en esa franja, región EU y `h2h` o `h2h,totals`. Filtrar por finalidad preasignada. No buscar otras líneas ni cambiar de región si faltan precios. Incluir todos los partidos que compartan esa lectura sin coste adicional.
6. La primera previa válida queda fija. El cierre es la última lectura válida de su ventana. No perseguir movimientos. Permitir un solo reintento por fallo transitorio si queda tiempo y crédito de incidencias. Nunca reconstruir cierres con datos recibidos después. Registrar la distancia real a T y los pares sin cierre.

El cierre observado es una aproximación. [El proveedor](https://the-odds-api.com/sports-odds-data/update-intervals.html) indica intervalos de actualización de alrededor de un minuto para esos mercados prepartido. No garantiza el último precio ejecutable. Comparar aparte las previas recibidas a 24 h ± 2 h para cuantificar la variación horaria. Si se compara con V2, registrar el desfase de emisión. Solo etiquetar como simultáneas las observaciones con diferencia de hasta 5 minutos. Ningún precio posterior al instante de una decisión puede usarse como si hubiera estado disponible entonces.

## 4. Planificación con capacidad limitada

Reservar primero los cierres de pares ya iniciados. Sobre el calendario mensual restante, contar las consultas únicas de 1X2 después de agrupar. El presupuesto de 2,5 es el sobrante ordinario. Añadir `totals` solo si hay sitio para las dos lecturas de un partido, descontando las franjas ya reservadas para ese mercado. La primera decisión de cobertura se toma antes de ver cuotas. Para cada liga con actividad repartir el saldo por proporción de partidos, con restos mayores y desempate por identificador de liga. Intentar cubrir al menos un par por liga cuando alcance.

Dentro de cada liga, elegir primero las parejas de franjas con más partidos completos por crédito adicional. Desempatar por fecha y después por identificador estable del encuentro. Contar los pares que se completan sin coste adicional. Reciclar el sobrante entre ligas con el mismo criterio. Si ni siquiera alcanza para 1X2, aplicar el mismo reparto al 1X2 y suspender nuevas reservas de goles. Si aparece un aplazamiento, recalcular únicamente el calendario futuro sin comprometer los cierres reservados. Separar las exclusiones por presupuesto de los fallos de oferta. Publicar la cobertura por liga y horario para hacer visible el sesgo hacia partidos simultáneos.

### Comprobación con un calendario completo

Recuento local de 2025/26, solo fechas y horas de los CSV de Football-Data. Se usó el horario tal como está registrado dentro de cada liga. Los cambios de hora, los límites de mes en UTC, la publicación tardía del calendario, las caídas y los aplazamientos pueden cambiar el consumo real. Se supuso que todos los eventos se conocían a tiempo, que los precios siempre se cobraban y que cada mes empezaba con 500 créditos. No se usaron resultados ni cuotas.

| Mes | Partidos | Franjas de cierre | Previas adicionales | Solo 1X2 | Ambos completos | Máximo de franjas extra para 2,5 |
|---|---:|---:|---:|---:|---:|---:|
| Jul 2025 | 20 | 19 | 6 | 25 | 50 | 25 |
| Ago | 291 | 238 | 38 | 276 | 552 | 174 |
| Sep | 287 | 232 | 38 | 270 | 540 | 180 |
| Oct | 285 | 222 | 45 | 267 | 534 | 183 |
| Nov | 334 | 271 | 32 | 303 | 606 | 147 |
| Dic | 300 | 248 | 36 | 284 | 568 | 166 |
| Ene 2026 | 330 | 267 | 41 | 308 | 616 | 142 |
| Feb | 354 | 300 | 45 | 345 | 690 | 105 |
| Mar | 301 | 236 | 33 | 269 | 538 | 181 |
| Abr | 352 | 296 | 51 | 347 | 694 | 103 |
| May | 319 | 176 | 36 | 212 | 424 | 212 |
| **Total** | **3.173** | **2.505** | **401** | **2.906** | **5.812** | **1.618** |

Con este calendario, dos lecturas independientes de 1X2 por partido costarían 6.346 créditos. Agrupar y reutilizar reduce el consumo teórico un 54,2 %. El 1X2 cabe en los once meses. Ambos mercados íntegros exceden 500 en nueve. Las 1.618 franjas adicionales son un techo de consultas, no un recuento de partidos con pares.

## 5. Validez de datos y auditoría

- Identidad unívoca por competición, temporada, identificador del proveedor, clubes con localía y hora confirmada. Si cambia T, conservar cada versión y volver a comprobar las ventanas. Ante cruce ambiguo, suspensión, discrepancia de horarios o inicio anticipado, apartar la observación dudosa. Verificar al final que la recepción precedió al inicio efectivo siempre que exista hora fiable.
- Rechazar cualquier lectura en juego, fuera de ventana o recibida con el partido ya iniciado. Usar hora de recepción UTC, no solo hora de envío. Exigir `last_update` del mercado no posterior a la recepción y con antigüedad máxima de 10 minutos en P o 3 minutos en C. Marcar el precio ausente o antiguo sin imputarlo. [La documentación](https://the-odds-api.com/liveapi/guides/v4/) indica que esa marca corresponde al mercado, no a cada selección.
- Solo cuotas decimales finitas y mayores que 1. Las tres opciones de 1X2 o los dos lados de 2,5 deben venir completos de la misma casa y lectura. Separar intercambios, cuotas a favor y en contra. No mezclar comisiones desconocidas con el consenso de casas.
- Para el consenso comparable usar las mismas tres o más casas convencionales disponibles en P y C. Quitar el margen proporcional dentro de cada casa y después normalizar las medianas por opción para que sumen uno. Guardar también el consenso de P con las casas disponibles en ese instante. La intersección con C solo sirve al análisis posterior. Pinnacle cuenta como una casa convencional y se informa también aparte si está disponible. Si falta C, la previa sigue contando como tal.
- Mantener en privado únicamente campos necesarios, con hora UTC, identidad, mercado, línea, casa, precios, marca de actualización, coste, origen y motivo de exclusión. Solo agregar, sin sobrescritura, sin claves ni URL autenticadas. Publicar únicamente agregados. Antes de implementar, verificar los permisos de retención aplicables.
- Medir por liga y mercado los partidos programados, con oferta, previstos en el presupuesto, con P, con C y con par válido. Incluir causas de ausencia, antigüedad, desfase, casas por par, coste total y créditos por par comparable. Informar denominadores y no extrapolar partidos no observados.

**Fin de la fase de diseño.** No se habilita el seguimiento. Los modelos quedan intactos y no se realizan apuestas. Cualquier implementación requiere aprobación posterior.
