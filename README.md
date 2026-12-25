# LuckyGuy

Código del bot de Telegram, las Mini Apps y el laboratorio de pronósticos prepartido de las ligas europeas.

## Componentes

- [main.py](main.py) inicia el bot. Las funciones de administración, bienvenida y comunidad están en [handlers](handlers/).
- [webapp](webapp/) contiene las interfaces. [webapp/lab](webapp/lab/) corresponde al panel de pronósticos y [webapp/wallet](webapp/wallet/) a la cartera.
- [modelo_europa](modelo_europa/) contiene los modelos y las herramientas de evaluación. El [protocolo de experimentos](modelo_europa/v2/paso15/experimentos.md) documenta los ensayos y sus límites.
- [FC.3](modelo_europa/v2/paso15/selector_2627/) es el ensayo de selección por enfrentamiento. V2 sigue siendo la referencia.
- [tests](tests/) contiene las pruebas del bot y de las interfaces.

## Instalación local en Windows

Usa Python 3.12 y Node.js con npm. En una copia nueva del proyecto, ejecuta en PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r modelo_europa/requirements.txt
npm install
if (-not (Test-Path .env)) { Copy-Item config.example .env }
```

Completa las credenciales y los identificadores de la instalación en el archivo local `.env`. Los importes de la plantilla son ejemplos. Para iniciar el bot con su configuración y recursos en su lugar, ejecuta `.\.venv\Scripts\python.exe main.py`. Evita usar el mismo token en dos procesos de sondeo.

## Archivos locales y privacidad

El repositorio guarda el código, plantillas y métricas agregadas de los experimentos recientes. El entorno de ejecución se conserva aparte. Al cambiar de equipo, restaura por un canal privado los recursos de `assets/lucky/`, la geolocalización local de `data/`, los datos deportivos autorizados en `modelo_europa/datos/`, las salidas del modelo, las referencias históricas y los registros privados que requiera cada proceso. Las comprobaciones de integridad de los experimentos necesitan sus archivos originales.

Los scripts de Windows específicos de la instalación deben revisarse antes de programar tareas. La clonación del repositorio no programa tareas ni activa retadores. El historial de usuarios, los enlaces de acceso, las sesiones, las cuotas privadas y las bases de datos se mantienen fuera de Git.
