# LuckyGuy — Telegram Mini App: Guía de Deploy

Esta carpeta contiene la Mini App web que se abre desde Telegram para detectar
el país del usuario y configurar idioma, moneda y casas de apuestas.

---

## Estructura

```
webapp/
  index.html   ← Pantalla completa de la Mini App
  style.css    ← Sistema de diseño oscuro premium
  app.js       ← Lógica: IP detect, Telegram SDK, casas de apuestas
```

---

## Opción A — GitHub Pages (Gratis, Recomendado para producción)

La Mini App es HTML/JS/CSS puro, no necesita servidor propio para el frontend.
El backend (FastAPI) corre junto con el bot.

### Pasos:

1. **Crea un repositorio** en GitHub (puede ser privado con Pages habilitado).

2. **Sube solo la carpeta `webapp/`** a la raíz del repo:
   ```bash
   git init luckyguy-webapp
   cd luckyguy-webapp
   cp -r /ruta/a/telegram-picks-bot/webapp/* .
   git add . && git commit -m "Initial Mini App"
   git remote add origin https://github.com/TU_USUARIO/luckyguy-webapp.git
   git push -u origin main
   ```

3. **Habilita GitHub Pages**:
   - Ve a Settings → Pages → Source: `main` branch, root `/`
   - Tu URL será: `https://TU_USUARIO.github.io/luckyguy-webapp`

4. **Configura el backend** para que el frontend pueda llamarlo:
   - En `webapp/app.js`, cambia `const API_BASE = window.location.origin;`
     por `const API_BASE = "https://tu-servidor.com"` (la IP/dominio de tu VPS)
   - O usa un servicio como Render.com (free tier) para el backend FastAPI

5. **Agrega la URL al `.env`**:
   ```
   WEBAPP_URL=https://TU_USUARIO.github.io/luckyguy-webapp
   ```

---

## Opción B — Mismo servidor (Bot + API + Webapp)

Si ya tienes un VPS/server donde corre el bot, el servidor FastAPI puede
servir también el frontend estático.

### Pasos:

1. **Instala dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Corre el servidor FastAPI** (en paralelo al bot):
   ```bash
   # En una terminal separada o con screen/tmux
   python -m api.webapp_server
   # O con uvicorn directamente:
   uvicorn api.webapp_server:app --host 0.0.0.0 --port 8080
   ```

3. **Configura HTTPS** (obligatorio para Telegram WebApps):
   - Usa **nginx** como reverse proxy con **Certbot** (Let's Encrypt gratis)
   - Ejemplo de config nginx:
     ```nginx
     server {
         listen 443 ssl;
         server_name tu-dominio.com;
         
         ssl_certificate     /etc/letsencrypt/live/tu-dominio.com/fullchain.pem;
         ssl_certificate_key /etc/letsencrypt/live/tu-dominio.com/privkey.pem;
         
         location / {
             proxy_pass http://127.0.0.1:8080;
             proxy_set_header Host $host;
             proxy_set_header X-Real-IP $remote_addr;
         }
     }
     ```

4. **Agrega la URL al `.env`**:
   ```
   WEBAPP_URL=https://tu-dominio.com
   ```

---

## Opción C — Desarrollo local con ngrok

Para probar la Mini App localmente antes de deployar.

### Pasos:

1. **Instala ngrok**: https://ngrok.com/download

2. **Corre el servidor FastAPI**:
   ```bash
   python -m api.webapp_server
   ```

3. **En otra terminal, tuneliza con ngrok**:
   ```bash
   ngrok http 8080
   ```
   Copia la URL `https://xxxx.ngrok.io`

4. **Agrega al `.env`**:
   ```
   WEBAPP_URL=https://xxxx.ngrok.io
   ```

5. **Reinicia el bot** para que recoja la nueva URL.

6. **Prueba**: en Telegram, haz `/start` → verás el botón "🌍 Configurar mi Región →"

---

## Registro de la Mini App en BotFather

Para que Telegram reconozca la Mini App oficialmente:

1. Abre `@BotFather` → `/mybots` → tu bot → **Bot Settings** → **Menu Button**
2. Escribe la URL de la Mini App
3. Opcionalmente: `/newapp` para crear un lanzador tipo `t.me/tu_bot/app`

---

## Variables de entorno relevantes

| Variable        | Descripción                                        | Ejemplo                                      |
|-----------------|----------------------------------------------------|----------------------------------------------|
| `WEBAPP_URL`    | URL HTTPS pública de la Mini App                   | `https://tuuser.github.io/luckyguy-webapp`   |
| `TELEGRAM_TOKEN`| Token del bot (también usado por el backend para validar initData) | `1234:ABCD...` |
| `WEBAPP_PORT`   | Puerto del servidor FastAPI (default: 8080)        | `8080`                                       |

---

## Endpoints del backend

| Método | Ruta                          | Descripción                                      |
|--------|-------------------------------|--------------------------------------------------|
| GET    | `/api/health`                 | Health check                                     |
| GET    | `/api/countries`              | Catálogo de países con moneda e idioma           |
| GET    | `/api/sportsbooks/{code}`     | Casas de apuestas para el país `code`            |
| POST   | `/api/preferences`            | Guarda país/idioma/moneda del usuario en SQLite  |

---

## Flujo completo

```
Usuario hace /start en el bot
        ↓
Bot detecta que country = "OTHER" (no configurado)
        ↓
Muestra botón: "🌍 Configurar mi Región →" [WebApp]
        ↓
Usuario toca → abre Mini App dentro de Telegram
        ↓
Mini App detecta IP → sugiere país automáticamente
        ↓
Usuario confirma o cambia → ve casas de apuestas de su país
        ↓
Toca "Confirmar" → POST /api/preferences → BD actualizada
        ↓
Mini App se cierra → bot ya tiene country/language/currency configurados
        ↓
Próximos mensajes del bot están personalizados al usuario
```
