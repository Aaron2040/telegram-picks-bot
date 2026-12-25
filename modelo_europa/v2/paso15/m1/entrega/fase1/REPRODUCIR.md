# M1 | Revisión y reproducción de la fase 1

Se usaron Windows, Python 3.12.14, NumPy 2.3.5, un hilo de OpenBLAS y UTF-8. No hay descargas. Los datos originales requieren acceso local autorizado. No se incluyen credenciales, ficheros de proveedores ni precios individuales. El commit de registro previo es d7ec12538b99cbb38c4397f8a9446dfde13a4035.

## Revisar la entrega sin volver a puntuar

Ejecutar en PowerShell desde la raíz con el entorno de Python del proyecto. Las pruebas de fase 1 trabajan sobre los archivos publicados. La prueba de reproducción de la fase 0 requiere las fuentes privadas y se omite si esas carpetas no existen.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
python -B -c "import platform, numpy; print(platform.python_version(), numpy.__version__)"
Set-Location modelo_europa/v2/paso15/m1
python -X utf8 -B -m unittest discover -s . -p "test_*.py" -v
Set-Location entrega/fase1
python -X utf8 -B -m unittest discover -s . -p "test_*.py" -v
```

Las métricas, los tramos y los intervalos están en resumen.json. Las ternas son media y percentiles 2,5 y 97,5. Los aciertos y las brechas se guardan como fracciones salvo los recuentos explícitos. En las diferencias la clave B, H2, Frecuencia o V2 identifica la referencia restada a M1. La clave principal incluye todos los pares y sensibilidad aplica residuo ≤ 0,03 sin entrenar de nuevo. Las medias de cada tramo usan su propio conjunto de partidos. El RPS se divide entre dos.

## Secuencia original de cálculo, solo para trazabilidad

Desde entrega/fase1 se ejecutaron estos comandos una vez, en orden, con las entradas locales verificadas. El segundo requiere los archivos históricos privados del proyecto. En la entrega cerrada se bloquea una nueva selección y una segunda evaluación. No borrar los sellos para ejecutar de nuevo.

```powershell
python -B desarrollo.py
python -B evaluar.py
```

El primero produce congelado.json solo con los dos años de desarrollo. El segundo verifica el cierre, reproduce los dos núcleos y la instantánea, construye los pares, marca inicio.txt antes de calcular las métricas y crea partidos.csv y resumen.json de forma exclusiva. Las fechas de los controles incluyen hora UTC. Los 10.000 remuestreos por fecha usan el generador de NumPy con semilla 2627. Los intervalos condicionales al conjunto de desarrollo no incluyen incertidumbre por selección de rho.

## Diccionario de partidos.csv

Una fila por combinación de temporada, liga, fecha y equipos. El resultado es local-visitante. El campo muestra distingue desarrollo, historico y secundario de las tres clases sin pareja. La última fecha de antecedentes se refiere al núcleo o a V2, cuando están presentes. Los identificadores de jornada vienen de V2. El residuo es el mayor error absoluto entre las probabilidades objetivo de los dos mercados y las de la matriz. lambda_local y lambda_visita son tasas ajustadas, no observaciones. Los valores no disponibles quedan vacíos.

Cada prefijo M1, B, H2, Frecuencia o V2 separa un método. p_1, p_x y p_2 corresponden a local, empate y visitante. p_resultado es la masa asignada al marcador real antes del piso numérico. marcador_1 a marcador_3 y sus probabilidades respetan el orden estable de la matriz. Los resultados son retrospectivos. Los datos de desarrollo no forman parte de la puntuación. No hay hora de captura de las cuotas.

## Huellas SHA-256

Las huellas son de los bytes de trabajo de la ejecución. Git puede normalizar saltos de línea. En M1, mercado.py y cobertura.py usaban CRLF, los archivos de ambas entregas se guardaron con LF. Para revisar una copia descargada, las pruebas normalizan solo esa diferencia. El proceso de cálculo exige los bytes originales. Los alias historico, parcial e historicos del inventario se describen en [la fase 0](../fase0/REPRODUCIR.md). Los demás nombres de fuentes locales son rutas desde la raíz del proyecto. En las referencias privadas se indica únicamente la huella y el nombre lógico.

### Inventario original y manifiestos

| Entrada | SHA-256 |
|---|---|
| `historico/2324/B1.csv` | `379d10bd92cecba6349f043f0661e3548e16d8053b234a7cace7493acfb72144` |
| `historico/2324/D1.csv` | `1de8bc12a133dbbf71bc6ffda62082642f087f61b1b7c15ae9f2d320876fb07e` |
| `historico/2324/E0.csv` | `b2e057b0ed959f198b0f63d2391c01239f3608e6de5db68edab3f88e04d07ff3` |
| `historico/2324/F1.csv` | `ca0a4bf51d5b1ccfd0e1558ea41de6bb829df6c96c759888a87248d296d5adb7` |
| `historico/2324/I1.csv` | `343a89db026fe4204ebeabd663cdfee8d02a45457828fc1cb63fa630ca170723` |
| `historico/2324/N1.csv` | `bbef260d01917668069697c60e5179571600ddca6f3cc353b81d46143697dad4` |
| `historico/2324/P1.csv` | `681e132bee3948b432436e907a935ea8fc4a8ccace86dad67d61be0159035758` |
| `historico/2324/SP1.csv` | `5323f596c7ed318e4bce95557a369d809d98501fa499ea5f41350cd45cf3c7d9` |
| `historico/2324/T1.csv` | `17097f7d31bad40f830dc6f0f85090e9f76876e6812ec14997bc80423a05924b` |
| `historico/2425/B1.csv` | `fcc3ec3a7bdd57ec42df76bb03aa1858ee18be88886a379f42b4c7b2e7f5d0eb` |
| `historico/2425/D1.csv` | `a295c58033cfe6393cbbc28f7db85671839b960c5f1153fd3678e20ad2adb92e` |
| `historico/2425/E0.csv` | `d0c8ce4a96d886cf60cf101f570f4a3893844226f91c7bd769eb568c49edbfa4` |
| `historico/2425/F1.csv` | `fe6ae6a0c30d05f0ac88e0fc4a31452c7203e2b444703dfa941e22f38f20ab63` |
| `historico/2425/I1.csv` | `79d87a5b18771e066ac7419b7876bfd9771a68ca117a9712375d6bc9685abee3` |
| `historico/2425/N1.csv` | `7f97f0a7fd1f9b2cff6ac09588cdc14fd07f19950cb75e821fa58ab41e541d0a` |
| `historico/2425/P1.csv` | `e3cceff81e471c59e72c1f60f81b2e62df21d1a58af167062d4915484da00255` |
| `historico/2425/SP1.csv` | `c086e96d6a53f6e6c0fce4e35db0d1728c773b4362323da0161a34769e315a36` |
| `historico/2425/T1.csv` | `fd91680cc815f356c94fdd733078431ca771707305994ec49c5f1270cf9c9f5c` |
| `historico/2526/B1.csv` | `7ba1d75b2f23ab6bf36952fa61b62e80905e2d38fa059ad389106772aebaf481` |
| `historico/2526/D1.csv` | `618301a4b39918225a8ccc57f0f839d675e1abd92fa3a3ccd9a67acd7c79dd7f` |
| `historico/2526/E0.csv` | `3e3a8352f9ada6789c508d6ca184424421fed56a30400904a4a327c583407e62` |
| `historico/2526/F1.csv` | `898b7ddcd373cfe955ae353b1a98cf7f1c8757ca10b69d53039f4e098e88f192` |
| `historico/2526/I1.csv` | `709ae279617d16af226312bcceac941e71241745ddaf950bdac2b83afad4fcbb` |
| `historico/2526/N1.csv` | `dfb092a866e0df4b4c8fde7778d47f41a4307f5c5ac5a6f55d2276e45c80e604` |
| `historico/2526/P1.csv` | `f1353dc7404bfa0d27daa3ca6c164bb450ec20558ee02fffb7160fae182213dc` |
| `historico/2526/SP1.csv` | `4ca2e285f3ee0702f6bc55fcaa4f5a15cb3aef6220735a1d15398131e21d63f5` |
| `historico/2526/T1.csv` | `d35e97d42b53ca870b13683da3998aa2758eeb43280fbe71d5d935bae47cdd23` |
| `historico/DNK.csv` | `8f0ee317b79962737e46f44a9d9646fb94087cfb7d52766f0e898f3e82db9626` |
| `historico/origen.jsonl` | `4ff2d4da1b0e1a4d0681174e3b2c9e8198b52b963078ecbefbe17369a2d62f64` |
| `historicos/revision.csv` | `b962d2a908f87116279edb445c70bc6d5bbfa0fb5fa0c8bcec977949138edfaa` |
| `parcial/B1.csv` | `f92f202f3a268b09f32d0ed4ef48d63f940afd6238dfe7387b16e0b5d40e097c` |
| `parcial/D1.csv` | `9e7e19d685694b143e9c4b34b5f9e5be7cc916bdcbda6e4c8b34204196602d33` |
| `parcial/DNK.csv` | `f6bf7c525c744549b1a736eac14a3d70a27470f8807210bf6a4c41129aa26e20` |
| `parcial/E0.csv` | `388aab6c8aa8ad2b4babc7974298ce110550bbb7217882b21230683d573e04e5` |
| `parcial/F1.csv` | `86dd192a6c4c1a86e81a5f6d1d7fb52a161fe7993725aa559db237aee89927eb` |
| `parcial/I1.csv` | `87c891ce0421128c0a4d456c317d9c4050f04f6a742c3e95a065311b2f5518d0` |
| `parcial/N1.csv` | `6591a062ed4e67258f7cde27ee2e473ca6a99ba385184e7ea974ced5c81e9ceb` |
| `parcial/P1.csv` | `9469e3fbce6f610618ece4e0d7f0f86f3037acceffbc083cf7856b518e6a5cbc` |
| `parcial/SP1.csv` | `7cba46bfcd9b539a552cd48981f60739072589bcc38b1785595e982978e0e70b` |
| `parcial/T1.csv` | `b9a5615c8428989f74fa82fb88b0a639210cb77c8d9d5b37f2708ee37ea1915d` |
| `parcial/origen.jsonl` | `1f2972de5732d46e7e96df24d3655da2e59878300956aba39d28267d03890bbf` |

### Diseño y desarrollo desde m1

| Entrada | SHA-256 |
|---|---|
| `cobertura.py` | `e6ab12e243f908a053e03de9aa45a4d6cbddcf051d605d3afda993da1124b6a9` |
| `entrega/fase0/partidos.csv` | `4f632f3341d4079a83fdda21edff6be25f76cfc963b369c231ed080f9ebc35cc` |
| `entrega/fase0/resumen.json` | `a5cfcb01ad910723294ee135dd1c3ed23d52a5eb9b03f68048e30dd628bde901` |
| `entrega/fase1/REGISTRO.md` | `bec814542cd44e37afe9d7ca4e65c6ce1c0e7557df912320362588ccba0760f4` |
| `entrega/fase1/desarrollo.py` | `b4fb2d8a6ce294c55b8628bb6e3e753422983eecc13886a26790749523599394` |
| `mercado.py` | `c1303272e75f657c7aab8ba16129ce645d1fc4276b44cbcb5c3734a1cb58a14d` |

### Referencias de H1/H2 y V2

| Entrada | SHA-256 |
|---|---|
| `modelo_europa/v2/goles_zip.py` | `bb9a5614bb85628ceda9b82fc2c66e3438086b831350ebceb7fba5736bf74fc3` |
| `modelo_europa/v2/paso15/[local]/temporada_2627.json` | `b36d3bace92c97639116411af5d97f67b55031c6bf371879f56ada44d483cd53` |
| `modelo_europa/v2/paso15/[local]/v2.json` | `fbdc2c80e8bff47e50a1ddca430355224c53f97588b44019f560465746c33bdd` |
| `modelo_europa/v2/paso15/capas.py` | `a009e7ec80933c7d3305121cbf08fe9f9ca130b0b426872e4e495ac77f65d902` |
| `modelo_europa/v2/paso15/config.json` | `16dbaee87058353b7aab3791968f145f4b23a5b8c0c51a3a860226f3000a0081` |
| `modelo_europa/v2/paso15/cuotas.py` | `8e0e7f95fb5d0393342ecde2f203b7ca0bccec4d52ab7fa0f611d27f990ba0fe` |
| `modelo_europa/v2/paso15/historicos/[local]/auditoria.json` | `fa9284d2463fd42e6d1c804785fb8585342b1d9ef416ebc53a4df21186965e88` |
| `modelo_europa/v2/paso15/historicos/[local]/pesos.json` | `ca98bd7534b74cde56ce04226823005e34eca14d3631317004a8c8ff26f737fe` |
| `modelo_europa/v2/paso15/historicos/alias.json` | `505be0c094d13770ec2da6e5bf6dc7f0c97b3bfcb19c1ffca2bf18adc80b6369` |
| `modelo_europa/v2/paso15/historicos/cobertura.py` | `5e38aa8008a2fd37404b5cc69457a0ca24240b57142f024c6a644669e7e3f74e` |
| `modelo_europa/v2/paso15/historicos/descarga_fd.py` | `46692d642132eb485c37326a8be80e3475bf47c65f8eb53482f2b2ea7b1c31c3` |
| `modelo_europa/v2/paso15/historicos/estudio.py` | `ab17acbb9bc6d75a78db38700082c60354e245a4242593417e02649b659acc4a` |
| `modelo_europa/v2/paso15/mercado_2627/[local]/corte.json` | `b89a9bd38cc62f0fa8dd57bf606b7469999b3a7bd07cbe3e668998f3dca7c8bc` |
| `modelo_europa/v2/paso15/mercado_2627/clubes.json` | `24061f00351867eba547797380e21d5f9a6c4297c8090fea7de551a33af582c5` |
| `modelo_europa/v2/paso15/registro.py` | `96449939aff5b3da7f97f56905cfd659ce531a938e71cde5aae5484fad1b155d` |

### Sellos y código en esta carpeta

| Entrada | SHA-256 |
|---|---|
| `congelado.json` | `4d382b08276c56e3d305d1940ab167cf52bc634919e0afc652db6d5e01d2f6b0` |
| `desarrollo.py` | `b4fb2d8a6ce294c55b8628bb6e3e753422983eecc13886a26790749523599394` |
| `evaluar.py` | `6841229afc0da165a5f033cdc2d4170adf70cc7663b53bf8a5fed1e0d585b218` |
| `inicio.txt` | `32c2683b082df459efddf2283589bc3711edfadc5b96096eaf53249e557faf2b` |
| `metricas.py` | `8f3b24edaf6c611c33d4e0a3d2eb26ff5e5855d184cb1c7237990f13a9f9b507` |
| `referencias.py` | `fd00f86ecdf309dfa5900d1c140657223f640b6e599af891468f47ae662b50ee` |

### Archivos de revisión

| Entrada | SHA-256 |
|---|---|
| `INFORME.md` | `b797b2e6770f274c2094fb6651c07b572abb5d18c53bf2b6b94ed8f9d1120b5f` |
| `partidos.csv` | `fcf62fbe762631c7d7df01134ee97807897b5d18f83b2ff67b7ce7572b092bff` |
| `pruebas.txt` | `455e03bfb77a6307c1a63017f7baa64769487cf58a38ba29c8d24ef89c7ac539` |
| `resumen.json` | `0ad45bdfffe9b3ccfecb5215efddbf577d3d58c6617785c60c1baaaf56e69490` |
| `test_fase1.py` | `f899989bc9ce6cc323996b957becd33a71f84bab9fd673c6dd75de97d41002d8` |
