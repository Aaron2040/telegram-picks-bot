# X9.1 en papel | Protocolo anterior al ajuste y la medición

Hipótesis única. Modelar por separado el total de goles y su reparto condicionado a ese total puede aumentar la cobertura de los tres marcadores y conservar el 1X2 de V2. Sin cuotas, emisiones, plazas, cambios al servicio, ni promociones. El sello temporal del registro es la fecha UTC del commit de este documento.

## Cortes e identidades

- Reutilizar la reconstrucción cronológica de entrenamiento de X7 a partir del histórico HU autorizado de X6 con 2023/24 como memoria y 3.208 partidos de liga de 2024/25 como objetivos. Mismas exclusiones e identidades que el proyecto. Solo partidos anteriores al día objetivo. Verificar que la muestra de desarrollo coincide con la huella guardada en X7. Es una aproximación nacional de las intensidades, sin el contexto UEFA completo. No abrir 2025/26 ni entrenar con la temporada 2026/27.
- Una sola receta, común a todas las ligas. Congelar los parámetros y la huella del código antes de la comparación. La evaluación usa solo los 1.320 partidos de las diez ligas de 2026/27 desde J2 al 22/12 ya examinados. Controlar fechas, hora histórica de corte cuando conste, identidad, terna calibrada, marcadores y resultado mediante el lector congelado de R3. Las medias previas de cada partido son la única entrada de X9. No actualizar los coeficientes en prueba. El objetivo real se utiliza exclusivamente al puntuar. No usar el rendimiento de esa muestra para elegir, reajustar, seleccionar ligas ni aprobar.

## Modelo de goles y ajuste

Si h y a son las medias de la rama correspondiente, s=h+a y r=log(h/a).

1. Total N con binomial negativa NB2 de media m=s exp(b0+b1 log(s/2,7)) y varianza m+αm².
2. Goles locales K dado N=n con beta-binomial de media n p, logit(p)=r+c0+c1 r+c2 r log((n+1)/(s+1)). Concentración igual a 1/δ. Goles visitantes n-K. El total hipotético n se recorre para predecir, jamás se introduce el total real del encuentro en la previsión.
3. Para ambos parámetros de dispersión usar la misma rejilla cerrada {0, 0,005, 0,01, 0,025, 0,05, 0,10, 0,20}. El cero es el límite Poisson o binomial. Conservar el límite si gana, sin imponer dispersión. Para cada etapa minimizar la suma de pérdidas logarítmicas de desarrollo más 6 veces la suma de cuadrados de sus coeficientes (L2 12), desde cero con L-BFGS-B y cotas [-1,1]. Elegir el mínimo por etapa, con desempate a menor dispersión. No ajustar por liga. Ningún hiperparámetro se elige con 2026/27.
4. Obtener P(i,j)=P(N=i+j) P(K=i dado N=i+j). Usar la malla del panel 0 a 23 por lado y normalizar, informando la mayor masa omitida. Ranking estable del proyecto. Para aislar el cambio distributivo, mantener las dos entradas de V2 como en X7. El marcador usa medias del panel y el 1X2 suma los signos de la matriz con medias UEFA y mantiene T=0,8. No mezclar con el activo ni recalibrar de nuevo.

## Evaluación

- Comparación pareada en los mismos partidos. Principales, aciertos top 3 y 1X2. Secundarias, marcador principal, log loss del marcador, log loss 1X2, RPS y empates. Contar aciertos ganados y perdidos por separado. Mostrar cobertura y ambas precisiones por liga. Control de la referencia publicada de V2 con 727 signos, 125 principales y 370 top 3.
- Diferencias X9 menos V2 con intervalos percentiles del 95 % mediante 10.000 remuestreos de fechas completas, semilla 2627. Los intervalos no corrigen el uso previo de esta muestra ni las múltiples comparaciones.
- Descartar si baja el top 3 o el 1X2, o empeora cualquiera de las dos pérdidas logarítmicas. Si ambos aciertos empatan, no avanzar. Un pase solo sería indicio exploratorio. La confirmación exigiría una autorización posterior, al menos 300 partidos nuevos y el protocolo prospectivo del proyecto. Entregar resultados agregados y detenerse.
