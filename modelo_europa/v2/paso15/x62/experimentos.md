# X6.2 | Protocolo previo y disponibilidad

Registro UTC 2026-12-26T19:53:36.483929Z. Único cambio respecto de las estimaciones archivadas de cada familia: incorporar el historial de liga que faltaba, conservando la información disponible en 2026/27. No se seleccionan parámetros ni se evalúa 2025/26. Las dos configuraciones y el criterio de corte de X6.1 ya estaban fijados en 2024/25. Usar exclusivamente 730 días de ventana, semivida 365 para V2 y 730 para H, sin añadir copas en la corrección histórica. Los efectos UEFA presentes en el 1X2 de V2 se conservan. Se retira la emisión de X6.1 y X6.2 queda fuera de producción.

## Hipótesis y comparación

Se investiga si añadir historia mejora el log loss 1X2 sin perder top 3. Evaluar solo la muestra descriptiva ya usada de 1.320 partidos de liga desde J2 hasta el 22 de diciembre de 2026, el mismo identificador y corte en ambos lados. Calcular 1X2, principal, top 3, log loss, RPS y MAE por equipo para cada estadística disponible. IC pareado del 95 % por fecha con 2.000 remuestreos del paso X6. Se informa también la réplica reducida de X6.1 como referencia histórica. Sin promoción, sin pruebas adicionales para elegir una variante.

## Método fijado

Para cada fecha y jornada usar exclusivamente partidos anteriores por fecha y jornadas inferiores en la liga actual. Fechas de 2025/26 solo como entradas anteriores de julio de 2025 a junio de 2026, sin etiquetas objetivo en esa campaña. Sin cuotas. Tres cálculos internos del mismo estimador congelado permiten aislar el efecto de incluir esos antecedentes. A carece de 2025/26, B contiene solo sus goles, C incorpora también las estadísticas verificables. No son candidatos para selección.

- Híbrido J2 conserva sus medias y proyecciones prepartido archivadas. Se multiplica su intensidad de gol por la razón C/A del estimador H y se integra la distribución de ritmo y dominio del paso 12 con los mismos parámetros. La referencia conserva su terna y top 3 registrados.
- V2 ya contemplaba goles de 2025/26. Sobre las intensidades prepartido de marcador y de UEFA del paso 13 se aplica el cociente C/B del núcleo de goles, ponderado al 75 %, y la razón de H anterior al 25 %. Para extraer el núcleo se deshace la mezcla geométrica de la réplica. Se conserva la temperatura 0,8. Sin duplicar los goles de la temporada anterior como si fueran nuevos partidos.
- A las demás medias archivadas se suma el cambio C menos A en el estimador histórico de cada familia, solo para campos con soporte. Se conservan las demás medias. Se respetan las restricciones físicas de los conteos y posesión. No se imputa un partido ni un cero al club sin cruce. Esos clubes aún pueden cambiar por el rival o la referencia de liga. Las actas de amarillas en conflicto quedan fuera.

## Fuentes y limitaciones

[Inventario por club](cobertura_club.csv). FD es Football-Data con la autorización adicional declarada para entrenar. XGM es XG Mind de ddzyx bajo CC BY 4.0, posesión agregada, identidad y goles coincidentes. ND indica ausencia de campo verificable. Las cifras son volumen de antecedentes, no rendimiento. Las fechas de publicación exactas de los CSV históricos no están certificadas.

No se reconstruyen los 267 predictores históricos del Híbrido. La información disponible de rivales, forma reciente, once y bajas, rendimiento individual, xG, calendario y UEFA se conserva indirectamente en las salidas originales de 2026/27. No hay un historial completo comparable de 2025/26 para esos bloques, pases y precisión, fueras de juego, remates bloqueados, paradas ni saques de banda. Las estadísticas y goles históricos de club disponibles figuran en el inventario. El uso de la distribución analítica de H en vez del muestreo puede resolver de manera distinta marcadores muy próximos.

X1c se mantiene independiente de X6. El contraste adicional será X1a rodante menos núcleo rodante, sobre las predicciones de 2024/25 ya seleccionadas, sin reentrenar. Remuestreo pareado de fechas completas con reemplazo (10.000, semilla 2612). Misma muestra por objetivo, percentiles 2,5 y 97,5. Comparación exploratoria, sin corregir selección retrospectiva ni multiplicidad.
