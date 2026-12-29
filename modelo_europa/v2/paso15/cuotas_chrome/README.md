# Cuotas prepartido desde Chrome

Capturador independiente para el estudio privado de 2026/27. Usa un perfil efímero de Google Chrome sin sesión. Solo permite navegar a los CSV públicos indicados abajo. No consulta una API de cuotas, no usa la sesión habitual del navegador ni accede al registro de X16.

## Consulta y control en PowerShell

Desde la raíz del proyecto, con la cuenta que instaló la tarea, ejecuta

```powershell
$d = "modelo_europa/v2/paso15/cuotas_chrome"
$py = "$d/privado/arranque/Scripts/python.exe"
& $py -B "$d/captura.py" estado
& "$d/programar.ps1" estado
& "$d/verificar_arranque.ps1"
```

Para pausar o reanudar la tarea usa `& "$d/programar.ps1" pausar` o `& "$d/programar.ps1" reanudar`. La acción `quitar` elimina únicamente la tarea LuckyGuy-CuotasChrome. Los datos permanecen en el disco. El comando `& $py -B "$d/captura.py" capturar` respeta las mismas ventanas y límites, incluso si se ejecuta varias veces. Un código 0 puede indicar que no correspondía descargar.

La tarea usa la cuenta propietaria con S4U y permisos limitados. Windows la ejecuta sin guardar contraseña y sin exigir una sesión interactiva. Arranca un minuto después del inicio del sistema y necesita red disponible. Ejecuta pythonw.exe directamente con Chrome en modo headless. Intenta recuperar los turnos pendientes dentro de las ventanas permitidas. Si ya se descargaron los datos, no repite la descarga. En Perú la ejecución diaria es a las 22:15 del día anterior al UTC, con ejecuciones adicionales los martes a las 09:15 y viernes a las 13:15. La planificación se instala con la zona horaria local de Windows. Al cambiar de zona conviene reinstalarla.

## Fuentes y alcance

- [Open Matchday](https://github.com/oladeeayo/open-matchday) comparte CSV para investigación no comercial. Una revisión diaria desde las 03:00 UTC del archivo `odds_markets_2627.csv` por liga. Se utiliza el precio actual de tiempo reglamentario y la hora UTC del identificador. Ausencia de archivo (404) y caída de conexión se registran por separado. Los precios pueden estar retrasados.
- [Football-Data](https://football-data.co.uk/matches.php) publica un archivo de próximos partidos para todas sus ligas principales. El capturador intenta una descarga los martes desde las 14:00 UTC y los viernes desde las 18:00 UTC, hasta medianoche. Control local de dos intentos en siete días. Su [política de uso](https://football-data.co.uk/contact.php) limita también las descargas realizadas fuera de este programa. Evita otros procesos sobre el mismo sitio. Uso privado o académico. Se interpretan horas británicas y columnas previas por casa. Se excluyen máximos, promedios y cuotas de cierre.
- Las ligas son Inglaterra, España, Italia, Alemania, Francia, Países Bajos, Portugal, Bélgica, Turquía y Dinamarca. La disponibilidad cambia con el calendario y el proveedor. Se reporta por fuente para no duplicar encuentros de nombres distintos. Cada fila de cobertura cuenta partidos con al menos una casa completa en esa categoría. El guion indica ausencia. La columna de goles incluye cualquier línea completa.
- Estas fuentes no ofrecen precios verificables de córners ni amarillas en los archivos examinados. No se convierten conteos de juego en cuotas. No hay captura automática desde sitios sin autorización. Ninguna observación diaria se identifica como cierre oficial.

## Registro y complementos

En `privado/cuotas.sqlite` la tabla `cuotas` conserva por separado la hora observada y la de registro en UTC, la fuente, liga, equipos, inicio, casa, mercado, línea y precios decimales en orden local/empate/visita o más/menos. El registro solo acepta filas anteriores al inicio publicado. No comprueba adelantos o aplazamientos fuera del archivo. Los precios 1X2 y los de totales nunca se completan cruzando casas. Las tablas `intentos` y `actividad` registran reservas y diagnósticos. No se guardan CSV de terceros descargados por Chrome.

Si se dispone de archivos autorizados de mercados adicionales, el capturador importa CSV UTF-8 de `privado/entrada/` durante cada ciclo. También se puede ejecutar `& $py -B "$d/captura.py" importar` sin abrir Chrome. La cabecera es

```csv
league,home,away,start_utc,captured_utc,source,book,market,line,over,under
```

Usa ENG, ESP, ITA, GER, FRA, NED, POR, BEL, TUR o DEN, horas ISO 8601 con zona, una fuente identificable, mercado `corners` o `amarillas` y punto decimal. Se omiten filas sin precios válidos, capturas futuras y partidos iniciados. El operador debe verificar la procedencia. El programa no vuelve a visitar enlaces del archivo.

## Instalación aislada y pruebas

Requiere Windows, Python 3.11 o 3.12 independiente de los alias de Microsoft Store y Chrome instalado. Para otro equipo, desde la raíz del proyecto, define primero las variables anteriores y ejecuta

```powershell
python -m venv "$d/privado/arranque"
& $py -m pip install playwright==1.66.1 tzdata==2026.6
& $py -B -m unittest discover -s $d -v
```

Para registrar el disparador de arranque abre PowerShell como administrador con la misma cuenta y vuelve a definir la variable `$d`. En una instalación nueva ejecuta `& "$d/programar.ps1" instalar`. Para migrar la tarea interactiva existente usa `& "$d/programar.ps1" comprobar` y luego `& "$d/programar.ps1" arranque`. La migración conserva los tres horarios y el registro privado. Verifica con `& "$d/verificar_arranque.ps1"`.

Las pruebas usan datos sintéticos y respuestas locales interceptadas en el navegador de prueba. No consumen descargas del proveedor.
