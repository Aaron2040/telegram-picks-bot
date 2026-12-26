# X1 | Fase 0b. Revisión previa de factores

Se conserva el [protocolo anterior a la medición](../../desarrollo/PROTOCOLO.md). Solo se admitieron las claves 2023/24 y 2024/25, con 3.249 y 3.208 partidos de las diez ligas. Se excluyeron los dos conflictos históricos ya identificados en el inventario. Los criterios son 80 % del universo, 70 % por liga y al menos 100 encuentros por liga y temporada. En el grupo de variables estrictas siguen vigentes 95 % y 90 %.

| Variable | Entrenamiento | Ajuste | Decisión |
|---|---:|---:|---|
| Descanso en liga | 3.153 (97,05 %) | 3.115 (97,10 %) | X1a y X1b |
| Goles a favor y en contra según sede | 2.674 (82,30 %) | 3.055 (95,23 %) | X1a y X1b |
| Seis historiales conjuntos de acciones | 2.797 (86,09 %) | 2.946 (91,83 %) | X1a y X1b en nueve ligas |
| Carga europea documentable | 3.249 (100 %) | 3.208 (100 %) | Solo X1b |
| Con al menos un club con carga europea | 698 | 800 | Recuento de exposición, independiente de la cobertura |
| xG por tiro con demora nominal | 2.209 (67,99 %) | 2.545 (79,33 %) | Excluido por cobertura y datación |
| xG por tiro acreditado a fecha previa | 0 | 0 | Sin evidencia temporal suficiente |

## Dos factores nuevos

**Carga europea, relacionada con F.** [OpenFootball](https://github.com/openfootball/champions-league) publica calendarios CC0. Se validaron las [tres competiciones de 2023/24](https://github.com/openfootball/champions-league/tree/master/2023-24) y [las de 2024/25](https://github.com/openfootball/champions-league/tree/master/2024-25). Se cuentan 125, 141 y 141 partidos en la primera campaña y 189, 189 y 153 en la segunda, respectivamente para Champions, Europa League y Conference. La auditoría de alias incluye a Mónaco en la liga francesa. Cada encuentro de los clubes estudiados aporta solo que se jugó en la fecha indicada. El propio día queda excluido. La fecha de juego anterior es evidencia retrospectiva, sin sello horario de publicación del archivo. No se cuentan previas, supercopas ni copas nacionales. Un cero significa ausencia en esos seis calendarios durante la ventana. F medía minutos previos del once. Su resultado anterior no justificó adoptarlo y aquí se ensaya otra medida.

**Calidad de ocasiones, relacionada con O.** El [archivo de XG Mind](https://github.com/ddzyx/xgmind-football-xg-dataset) se publica bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Se filtraron y agregaron datos por equipo, rival, competición, fecha y temporada. Los campos de tiros y xG proceden de la misma fila. La edición abierta declara una demora de 30 días. Incluso simulando 31 días de separación, la media sobre tres de los cinco antecedentes elegibles no alcanza el mínimo. No se acredita la fecha en la que cada xG entró en el archivo. Se excluye toda la variable. El ensayo anterior O usaba otra combinación de xG por tiro y tampoco fue adoptado. La posesión final solo sirve como etiqueta de su propio objetivo.

## Permisos y factores pendientes

- [Football-Data](https://football-data.co.uk/contact.php) limita su oferta pública. Para los archivos locales se cuenta con la autorización adicional de entrenamiento declarada por el usuario. No se ha verificado un contrato ni se redistribuyen registros de origen. De las ediciones anuales solo se leen columnas deportivas. Dinamarca y XG Mind vienen en archivos multitemporada, filtrados por temporada antes de proyectar estadísticas.
- [Openplay, Noah Bair](https://github.com/lmmaster/openplay) ofrece datos de jugadores, alineaciones y eventos bajo CC BY 4.0. Las actas reconstruidas no acreditan la publicación del once oficial o de la designación arbitral antes del inicio. Alcance de sus cinco grandes ligas insuficiente para la cobertura general. Los [datos abiertos de StatsBomb](https://github.com/hudl/open-data) también son parciales y tienen requisitos de atribución. No se importó ninguno de esos conjuntos.
- Para bajas, sanciones y cambios de técnico no se encontró una colección gratuita con derecho confirmado y constancia previa suficiente por equipo. Para partidos decisivos y clásicos siguen faltando reglas de competición históricas completas y un catálogo de rivalidades fechado. La falta de documentación no se convirtió en una etiqueta negativa.
- [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) permite usar datos estructurados CC0. Faltan sedes efectivas con periodo de validez y origen de los trayectos. Tampoco se incorpora [Open-Meteo](https://open-meteo.com/en/docs/previous-runs-api), sujeto a sus [condiciones](https://open-meteo.com/en/terms). Sin sede verificada y emisión previa no se puede asignar pronóstico meteorológico. No se han usado observaciones posteriores.
- Estas revisiones de catálogos no constituyen un censo de todos los proveedores. La cobertura de fuentes que no se descargaron es indeterminada. No se incorpora ninguna de esas variables.

## Soporte conjunto

En las nueve ligas con acciones, 2.519 de 3.056 partidos de entrenamiento y 2.813 de 3.016 de ajuste tienen todos los antecedentes para goles. Para posesión son 2.204 de 2.676 y 2.493 de 2.674 en ocho ligas. Dinamarca sigue en el núcleo de goles. El bloque de acciones no pasa allí. Turquía y Dinamarca quedan fuera del objetivo de posesión. La carga europea pasa en todas las ligas, pero se añade solo donde X1a tiene soporte para comparar el efecto adicional. El resto usa la misma predicción del núcleo en ambos candidatos.

[Desglose de umbrales, partidos por liga y huellas de los calendarios](cobertura.json). No se puntuaron modelos para estas decisiones.
