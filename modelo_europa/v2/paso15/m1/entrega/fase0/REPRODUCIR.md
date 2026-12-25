# Reproducción de M1, fase 0

Base del proyecto en main al crear la rama m1-mercado, commit `43a96fc11b3fbbac662df0b7671697298a81767f`. Entorno de referencia Windows, Python 3.12.14 y NumPy 2.3.5. Usar una copia de trabajo de esta rama con los datos locales autorizados. No hay descargas.

## Comandos de PowerShell desde la raíz del repositorio

```powershell
Set-Location modelo_europa/v2/paso15/m1
python -B -c "import platform, numpy; print(platform.python_version(), numpy.__version__)"
python -B cobertura.py
python -X utf8 -B -m unittest discover -s . -p "test_*.py" -v
```

La primera herramienta comprueba los CSV contra los manifiestos y regenera solo partidos.csv y resumen.json. Comparar sus huellas de entrada con las de abajo antes de interpretar los recuentos. El segundo comando de cálculo ejecuta las nueve pruebas y muestra la salida recogida en pruebas.txt. El tiempo de ejecución y el error de redondeo pueden variar. Sin los datos de origen se puede ejecutar solo la línea de pruebas sobre los archivos de entrega ya incluidos. En ese caso se omite el cotejo local si faltan las carpetas.

## Entradas locales y SHA-256

Las rutas de la tabla son alias relativos a los siguientes directorios.

- `historico` corresponde a `modelo_europa/datos/footballdata`.
- `parcial` corresponde al subdirectorio local `privado` de `modelo_europa/v2/paso15/mercado_2627`.
- `historicos` corresponde a `modelo_europa/v2/paso15/historicos`.

Los 38 CSV de mercados, los dos manifiestos y la revisión de identidades se leen localmente. La incidencia de fecha de Vallecano contra Athletic se conserva explícitamente en cobertura.py. Las columnas de partidos.csv con prefijo p_ siguen el orden local, empate, visitante, más de 2,5 y menos de 2,5. Los indicadores con_1x2 y con_ou se calculan por separado. Solo las filas con estado apto incluyen probabilidades.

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
