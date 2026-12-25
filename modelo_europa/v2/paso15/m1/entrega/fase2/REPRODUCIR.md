# Reproducir y capturar M1

Ejecutar desde la raíz de telegram-picks-bot con la rama m1-mercado. En este equipo se comprobó el comando con Python 3.11.9 y NumPy 2.3.0. La primera lectura, el cálculo y las pruebas usaron Python 3.12.14 y NumPy 2.3.5. Se requiere la base de zonas horarias para Europe/London al importar Football-Data. La máquina debe tener acceso al calendario, las emisiones y los resultados privados del proyecto. La copia de Git no incluye esos datos.

## Comandos manuales de PowerShell

```powershell
$M1 = "modelo_europa/v2/paso15/m1/entrega/fase2/capturar.py"
python -B $M1
```

El comando predeterminado obtiene una nueva revisión de Premier y registra cada partido admisible. Para participar en la muestra principal hay que ejecutarlo justo antes de una emisión nueva de V2 de modo que la lectura y el cálculo terminen en el mismo minuto UTC que la emisión, sin superarla. Al aparecer V2, ejecutar el informe para vincular por liga, fecha, jornada, ambos equipos e inicio. No dispara V2 por sí mismo.

```powershell
python -B $M1 --informe
python -B $M1 --cerca
```

El primero vuelve a leer los lotes sellados y los resultados de V2. El segundo captura Premier dentro de los últimos 30 minutos. Si no hay inicios en ventana, sale sin consultar la fuente. Las lecturas se añaden como lotes independientes. Un reintento no reemplaza el lote anterior. El último partido de cada ventana solo puede incorporarse antes del inicio.

Importación opcional del fichero de próximos partidos obtenido manualmente desde [Football-Data](https://www.football-data.co.uk/matches.php) para el estudio privado. Usar el fichero actualizado y respetar sus condiciones. No se toma la hora de modificación del archivo como si fuera una captura histórica.

```powershell
python -B $M1 --football-data "$HOME/Downloads/fixtures.csv"
python -B $M1 --football-data "$HOME/Downloads/fixtures.csv" --cerca
```

Cada informe posterior tiene una carpeta local nueva, indicada en consola. Los originales, ofertas exactas, matrices y lotes quedan dentro de la carpeta ignorada privado, junto al programa. La instantánea compartida de la fase no se sobrescribe. No hay conexión a la tarea de Windows.

## Pruebas de la entrega

```powershell
python -X utf8 -B -m unittest discover -s modelo_europa/v2/paso15/m1/entrega/fase2 -p "test_fase2.py" -v
```

Las pruebas comprueban el corte publicado y usan datos sintéticos sin consultas externas. Leer una revisión posterior puede producir otra cobertura. La primera instantánea procede de [Open Matchday](https://github.com/oladeeayo/open-matchday/tree/3a0f7d10f4464de0567b3166422b6f1cef472228/data/ENG_1_premier-league). Las marcas UTC y huellas de los CSV privados están en resumen.json. Las huellas de los registros de V2 son las de los archivos locales leídos para esta entrega. Sus nombres se abrevian para evitar divulgar rutas privadas.

## SHA-256 de las entradas y archivos de control

| Entrada | SHA-256 |
| --- | ---: |
| odds_fixtures_2627.csv | `00269aa3a98e7d693963444b3ebc57e747adade474ba5c33ab3830bb8a4a6d32` |
| odds_markets_2627.csv | `508cda088ebb93784b6e1e07696eaf2a5a245f1f6712617ec0bcdad6560100f4` |
| REGISTRO.md | `36ea944395c436e462ca7b70d8c499099609577afeee47d1cb9fe451b8441a00` |
| ../fase1/congelado.json | `4d382b08276c56e3d305d1940ab167cf52bc634919e0afc652db6d5e01d2f6b0` |
| ../../mercado.py | `c1303272e75f657c7aab8ba16129ce645d1fc4276b44cbcb5c3734a1cb58a14d` |
| ../../cobertura.py | `e6ab12e243f908a053e03de9aa45a4d6cbddcf051d605d3afda993da1124b6a9` |
| lectura.py | `d2cf9acd985a111fc0f2f881bdccf2bee46d32c9a5f8394273d27a0042a4d8ca` |
| fuente.py | `13bee7a18a8baabc5987b209c253367957277b3750bfca6a27eee1eeed1b0755` |
| capturar.py | `2a3c81da04a614f5235251b84dda6a09c9832616943733d301a3ec63f3f31bee` |
| informe.py | `45fa64ea93e36cd338408ed7a09ddce7fc49388f9492161c14ded05d0c291365` |
| test_fase2.py | `655f2a9ae3565cb7dcd4ec49a75f71e02f05960565d6aa9fa541692f8a4ef639` |
| partidos.csv | `42f195b3a19e2faa3fca6ce685471c1158dd494a048be732cbf109d4c264e712` |
| resumen.json | `983cfb66d13aac31d8db8f574b7aa45c5babdd8d1b5b43c550bcc24e64e4b43b` |
| pruebas.txt | `ec04d3d19c3dd59f523a91c3bca07db2c5729c780a6e94512cbad64b2dfe82d3` |
| paso15/protocolo.py | `bec627753cc2d3c340b7234e85fca9e40d542805ac115d67b35eb5886c1ca4db` |
| paso15/capas.py | `a009e7ec80933c7d3305121cbf08fe9f9ca130b0b426872e4e495ac77f65d902` |
| paso15/registro.py | `96449939aff5b3da7f97f56905cfd659ce531a938e71cde5aae5484fad1b155d` |
| paso15/r1/config.json | `6cc71e701a238b6cf9423748034f272ff5a4a10b1fcea3258ff835d5b7c4441f` |
| Emisiones base | `2eeaa6b4628e2dd17a12e3cd4562c2f435e65aeae2174e510be7000617c719f9` |
| Lote 1 eventos.jsonl | `7f2c5acada111bae80c468f26ab587ad7fcf3e2e17ad38558d453b028cf8b854` |
| Último lote calendario.json | `20f88a17f59331499395748335f9d4c85d78c27ff6d7d9a4a0481dcb835359e5` |
| Último lote finales.json | `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a` |
| Captura 2026-12-25T180032- | `adb7777c38aa3f3498d9abed0f2f3c2d339db40622b7de424e16cc415fd0e119` |
