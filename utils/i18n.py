# utils/i18n.py
# Módulo de Internacionalización (i18n) para 5 idiomas y gestión de países/monedas

from telegram import InlineKeyboardMarkup
from utils.buttons import inline_button

# ──────────────────────────────────────────────
# 5 Lenguajes Principales
# ──────────────────────────────────────────────
LANGUAGES = {
    "en": {"name": "English", "flag": "🇬🇧"},
    "es": {"name": "Español", "flag": "🇪🇸"},
    "pt": {"name": "Português", "flag": "🇧🇷"},
    "fr": {"name": "Français", "flag": "🇫🇷"},
    "de": {"name": "Deutsch", "flag": "🇩🇪"},
}

DEFAULT_LANG = "en"

# ──────────────────────────────────────────────
# Catálogo de Países y Monedas
# ──────────────────────────────────────────────
COUNTRIES = {
    "US": {"name": "United States", "flag": "🇺🇸", "currency_code": "USD", "currency_symbol": "$"},
    "ES": {"name": "España",        "flag": "🇪🇸", "currency_code": "EUR", "currency_symbol": "€"},
    "MX": {"name": "México",        "flag": "🇲🇽", "currency_code": "MXN", "currency_symbol": "$"},
    "CO": {"name": "Colombia",      "flag": "🇨🇴", "currency_code": "COP", "currency_symbol": "$"},
    "AR": {"name": "Argentina",     "flag": "🇦🇷", "currency_code": "ARS", "currency_symbol": "$"},
    "PE": {"name": "Perú",          "flag": "🇵🇪", "currency_code": "PEN", "currency_symbol": "S/"},
    "CL": {"name": "Chile",         "flag": "🇨🇱", "currency_code": "CLP", "currency_symbol": "$"},
    "EC": {"name": "Ecuador",       "flag": "🇪🇨", "currency_code": "USD", "currency_symbol": "$"},
    "BR": {"name": "Brasil",        "flag": "🇧🇷", "currency_code": "BRL", "currency_symbol": "R$"},
    "GB": {"name": "United Kingdom","flag": "🇬🇧", "currency_code": "GBP", "currency_symbol": "£"},
    "FR": {"name": "France",        "flag": "🇫🇷", "currency_code": "EUR", "currency_symbol": "€"},
    "DE": {"name": "Germany",       "flag": "🇩🇪", "currency_code": "EUR", "currency_symbol": "€"},
    "IT": {"name": "Italy",         "flag": "🇮🇹", "currency_code": "EUR", "currency_symbol": "€"},
    "CA": {"name": "Canada",        "flag": "🇨🇦", "currency_code": "CAD", "currency_symbol": "$"},
    "AU": {"name": "Australia",     "flag": "🇦🇺", "currency_code": "AUD", "currency_symbol": "$"},
    "OTHER": {"name": "Other Country / Otro", "flag": "🌍", "currency_code": "USD", "currency_symbol": "$"},
}

DEFAULT_COUNTRY = "OTHER"

# Mapeo automático de país a idioma
COUNTRY_TO_LANGUAGE = {
    "US": "en", "GB": "en", "CA": "en", "AU": "en",
    "ES": "es", "MX": "es", "CO": "es", "AR": "es",
    "PE": "es", "CL": "es", "EC": "es",
    "BR": "pt",
    "FR": "fr",
    "DE": "de", "IT": "en", # Fallback for IT
    "OTHER": "en",
}

def get_language_for_country(country_code: str) -> str:
    return COUNTRY_TO_LANGUAGE.get(country_code, "en")

# ──────────────────────────────────────────────
# Catálogo de Traducciones (5 Idiomas)
# ──────────────────────────────────────────────
STRINGS = {
    # ── Selección de País e Idioma ──
    "select_country_title": {
        "en": "🌍 *Select your Country of Origin:*",
        "es": "🌍 *Selecciona tu País de Origen:*",
        "pt": "🌍 *Selecione seu País de Origem:*",
        "fr": "🌍 *Sélectionnez votre Pays d'Origine:*",
        "de": "🌍 *Wählen Sie Ihr Herkunftsland aus:*",
    },
    "select_language_title": {
        "en": "🗣️ *Select your preferred Language:*",
        "es": "🗣️ *Selecciona tu Idioma de preferencia:*",
        "pt": "🗣️ *Selecione seu Idioma preferido:*",
        "fr": "🗣️ *Sélectionnez votre Langue préférée:*",
        "de": "🗣️ *Wählen Sie Ihre bevorzugte Sprache aus:*",
    },
    "country_set_confirm": {
        "en": "✅ Country set to *{country_name}* ({flag}). Default currency: *{currency_code} ({currency_symbol})*.",
        "es": "✅ País configurado a *{country_name}* ({flag}). Moneda predeterminada: *{currency_code} ({currency_symbol})*.",
        "pt": "✅ País definido para *{country_name}* ({flag}). Moeda padrão: *{currency_code} ({currency_symbol})*.",
        "fr": "✅ Pays configuré sur *{country_name}* ({flag}). Devise par défaut: *{currency_code} ({currency_symbol})*.",
        "de": "✅ Land eingestellt auf *{country_name}* ({flag}). Standardwährung: *{currency_code} ({currency_symbol})*.",
    },
    "language_set_confirm": {
        "en": "🌐 Language set to *{lang_name}* ({flag}).",
        "es": "🌐 Idioma configurado a *{lang_name}* ({flag}).",
        "pt": "🌐 Idioma definido para *{lang_name}* ({flag}).",
        "fr": "🌐 Langue configurée sur *{lang_name}* ({flag}).",
        "de": "🌐 Sprache eingestellt auf *{lang_name}* ({flag}).",
    },
    
    # ── Mensajes de LivePicks ──
    "welcome_livepicks_info": {
        "en": "🌟 *Unlock LivePicks VIP*\n\nGet exclusive in-play predictions with Kelly criterion analysis for only *{stars} ⭐ Stars*.",
        "es": "🌟 *Desbloquea LivePicks VIP*\n\nRecibe pronósticos en vivo exclusivos con análisis de criterio de Kelly por solo *{stars} ⭐ Stars*.",
        "pt": "🌟 *Desbloqueie LivePicks VIP*\n\nReceba previsões ao vivo exclusivas com análise do critério Kelly por apenas *{stars} ⭐ Stars*.",
        "fr": "🌟 *Débloquez LivePicks VIP*\n\nObtenez des prédictions en direct exclusives avec analyse du critère de Kelly pour seulement *{stars} ⭐ Stars*.",
        "de": "🌟 *LivePicks VIP freischalten*\n\nErhalte exklusive Live-Vorhersagen mit Kelly-Kriterium-Analyse für nur *{stars} ⭐ Stars*.",
    },
    "welcome_livepicks_paid": {
        "en": "🎉 *Payment Successful! Welcome to LivePicks VIP*\n\nClick the link below to join our exclusive channel:",
        "es": "🎉 *¡Pago exitoso! Bienvenido a LivePicks VIP*\n\nHaz clic en el enlace de abajo para unirte a nuestro canal exclusivo:",
        "pt": "🎉 *Pagamento bem-sucedido! Bem-vindo ao LivePicks VIP*\n\nClique no link abaixo para entrar em nosso canal exclusivo:",
        "fr": "🎉 *Paiement réussi ! Bienvenue dans LivePicks VIP*\n\nCliquez sur le lien ci-dessous pour rejoindre notre canal exclusif:",
        "de": "🎉 *Zahlung erfolgreich! Willkommen bei LivePicks VIP*\n\nKlicke auf den untenstehenden Link, um unserem exklusiven Kanal beizutreten:",
    },
    "join_livepicks_btn": {
        "en": "🔗 Join LivePicks Channel",
        "es": "🔗 Unirme al canal LivePicks",
        "pt": "🔗 Entrar no canal LivePicks",
        "fr": "🔗 Rejoindre le canal LivePicks",
        "de": "🔗 LivePicks Kanal beitreten",
    },

    # ── Configuración de Banca ──
    "ask_bankroll_prompt": {
        "en": (
            "🏦 *Bankroll Setup*\n\n"
            "Welcome {name}! To provide personalized low-risk or high-risk bet suggestions, "
            "we need to know your initial bankroll in your currency: *{currency_code} ({currency_symbol})*.\n\n"
            "📝 *Enter your initial bankroll:* (e.g., 100, 500, 1000)\n\n"
            "_Type /cancelar to skip this step for now._"
        ),
        "es": (
            "🏦 *Configuración de tu Banca*\n\n"
            "¡Hola {name}! Para poder darte sugerencias personalizadas de bajo o alto riesgo, "
            "necesitamos saber tu banca inicial en tu moneda: *{currency_code} ({currency_symbol})*.\n\n"
            "📝 *Ingresa tu banca inicial:* (ej: 100, 500, 1000)\n\n"
            "_Escribe /cancelar para omitir este paso._"
        ),
        "pt": (
            "🏦 *Configuração da sua Banca*\n\n"
            "Olá {name}! Para fornecer sugestões personalizadas de baixo ou alto risco, "
            "precisamos saber sua banca inicial na sua moeda: *{currency_code} ({currency_symbol})*.\n\n"
            "📝 *Digite sua banca inicial:* (ex: 100, 500, 1000)\n\n"
            "_Digite /cancelar para ignorar este passo._"
        ),
        "fr": (
            "🏦 *Configuration de votre Capital*\n\n"
            "Bonjour {name} ! Pour vous fournir des suggestions de paris adaptées, "
            "nous avons besoin de connaître votre capital initial dans votre devise : *{currency_code} ({currency_symbol})*.\n\n"
            "📝 *Entrez votre capital initial :* (ex : 100, 500, 1000)\n\n"
            "_Tapez /cancelar pour passer cette étape._"
        ),
        "de": (
            "🏦 *Bankroll-Einrichtung*\n\n"
            "Hallo {name}! Um Ihnen personalisierte Wettempfehlungen zu geben, "
            "benötigen wir Ihr Startkapital in Ihrer Währung: *{currency_code} ({currency_symbol})*.\n\n"
            "📝 *Geben Sie Ihr Startkapital ein:* (z. B. 100, 500, 1000)\n\n"
            "_Geben Sie /cancelar ein, um diesen Schritt zu überspringen._"
        ),
    },
    "invalid_bankroll_number": {
        "en": "⚠️ Please enter a valid positive number greater than 0.\nExample: `500` or `1250.50`\n\n_Type /cancelar to skip._",
        "es": "⚠️ Por favor ingresa un número válido mayor a 0.\nEjemplo: `500` o `1250.50`\n\n_Escribe /cancelar para omitir._",
        "pt": "⚠️ Por favor, insira um número válido maior que 0.\nExemplo: `500` ou `1250.50`\n\n_Digite /cancelar para ignorar._",
        "fr": "⚠️ Veuillez entrer un nombre valide supérieur à 0.\nExemple : `500` ou `1250.50`\n\n_Tapez /cancelar pour passer._",
        "de": "⚠️ Bitte geben Sie eine gültige Zahl größer als 0 ein.\nBeispiel: `500` oder `1250.50`\n\n_Geben Sie /cancelar ein._",
    },
    "bankroll_set_success": {
        "en": (
            "✅ *Bankroll successfully set!*\n\n"
            "💰 Your initial bankroll: *{currency_symbol}{amount:,.2f} {currency_code}*\n\n"
            "📐 *How will recommendations work?*\n\n"
            "We use mathematical *Kelly Criterion* management to protect your capital and maximize long-term growth.\n\n"
            "For each tipster pick, the bot suggests exact amounts based on your risk preference:\n"
            "  🟢 *Low risk* — ¼ Kelly (max 3% of bankroll)\n"
            "  🟡 *Medium risk* — ½ Kelly (max 5% of bankroll)\n"
            "  🔴 *High risk* — Full Kelly (max 8% of bankroll)\n\n"
            "👇 *Main Menu:*"
        ),
        "es": (
            "✅ *¡Banca configurada exitosamente!*\n\n"
            "💰 Tu banca inicial: *{currency_symbol}{amount:,.2f} {currency_code}*\n\n"
            "📐 *¿Cómo funcionarán las sugerencias?*\n\n"
            "Utilizamos la gestión matemática del *Criterio de Kelly* para proteger tu capital y maximizar ganancias a largo plazo.\n\n"
            "Por cada pick publicado, el bot te sugerirá el monto exacto a apostar según tu nivel de riesgo:\n"
            "  🟢 *Bajo riesgo* — ¼ Kelly (máx 3% de tu banca)\n"
            "  🟡 *Medio riesgo* — ½ Kelly (máx 5% de tu banca)\n"
            "  🔴 *Alto riesgo* — Kelly completo (máx 8% de tu banca)\n\n"
            "👇 *Menú Principal:*"
        ),
        "pt": (
            "✅ *Banca configurada com sucesso!*\n\n"
            "💰 Sua banca inicial: *{currency_symbol}{amount:,.2f} {currency_code}*\n\n"
            "📐 *Como funcionarão as recomendações?*\n\n"
            "Usamos a gestão matemática do *Critério de Kelly* para proteger seu capital e maximizar seus ganhos.\n\n"
            "Para cada palpite publicado, o bot sugerirá o valor exato com base no seu nível de risco:\n"
            "  🟢 *Baixo risco* — ¼ Kelly (máx 3% da banca)\n"
            "  🟡 *Médio risco* — ½ Kelly (máx 5% da banca)\n"
            "  🔴 *Alto risco* — Kelly completo (máx 8% da banca)\n\n"
            "👇 *Menu Principal:*"
        ),
        "fr": (
            "✅ *Capital configuré avec succès !*\n\n"
            "💰 Votre capital initial : *{currency_symbol}{amount:,.2f} {currency_code}*\n\n"
            "📐 *Comment fonctionnent les recommandations ?*\n\n"
            "Nous utilisons la gestion mathématique du *Critère de Kelly* pour protéger votre capital.\n\n"
            "Pour chaque pronostic, le bot suggère le montant exact selon votre niveau de risque :\n"
            "  🟢 *Faible risque* — ¼ Kelly (max 3% du capital)\n"
            "  🟡 *Risque moyen* — ½ Kelly (max 5% du capital)\n"
            "  🔴 *Risque élevé* — Kelly complet (max 8% du capital)\n\n"
            "👇 *Menu Principal :*"
        ),
        "de": (
            "✅ *Bankroll erfolgreich eingerichtet!*\n\n"
            "💰 Ihr Startkapital: *{currency_symbol}{amount:,.2f} {currency_code}*\n\n"
            "📐 *Wie funktionieren die Empfehlungen?*\n\n"
            "Wir nutzen das mathematische *Kelly-Kriterium*, um Ihr Kapital zu schützen.\n\n"
            "Für jeden Tipp schlägt der Bot exakte Beträge basierend auf Ihrem Risiko vor:\n"
            "  🟢 *Niedriges Risiko* — ¼ Kelly (max 3% der Bankroll)\n"
            "  🟡 *Mittleres Risiko* — ½ Kelly (max 5% der Bankroll)\n"
            "  🔴 *Hohes Risiko* — Volles Kelly (max 8% der Bankroll)\n\n"
            "👇 *Hauptmenü:*"
        ),
    },

    # ── Menú Principal ──
    "welcome_existing": {
        "en": "👋 Welcome back, *{name}*!\n💰 Current bankroll: *{currency_symbol}{bankroll:,.2f} {currency_code}*\n\nWhat would you like to do today?",
        "es": "👋 ¡Hola de nuevo, *{name}*!\n💰 Tu banca actual: *{currency_symbol}{bankroll:,.2f} {currency_code}*\n\n¿Qué deseas hacer hoy?",
        "pt": "👋 Bem-vindo de volta, *{name}*!\n💰 Sua banca atual: *{currency_symbol}{bankroll:,.2f} {currency_code}*\n\nO que você gostaria de fazer hoje?",
        "fr": "👋 Bon retour, *{name}* !\n💰 Votre capital actuel : *{currency_symbol}{bankroll:,.2f} {currency_code}*\n\nQue souhaitez-vous faire aujourd'hui ?",
        "de": "👋 Willkommen zurück, *{name}*!\n💰 Aktuelle Bankroll: *{currency_symbol}{bankroll:,.2f} {currency_code}*\n\nWas möchten Sie heute tun?",
    },
    "menu_my_bankroll": {
        "en": "📊 My Bankroll",
        "es": "📊 Mi Banca",
        "pt": "📊 Minha Banca",
        "fr": "📊 Mon Capital",
        "de": "📊 Meine Bankroll",
    },
    "menu_update_bankroll": {
        "en": "⚙️ Update Bankroll",
        "es": "⚙️ Actualizar Banca",
        "pt": "⚙️ Atualizar Banca",
        "fr": "⚙️ Modifier Capital",
        "de": "⚙️ Bankroll Anpassen",
    },
    "menu_my_template": {
        "en": "📄 Download Template",
        "es": "📄 Descargar Plantilla",
        "pt": "📄 Baixar Planilha",
        "fr": "📄 Télécharger Modèle",
        "de": "📄 Vorlage Herunterladen",
    },
    "menu_set_bankroll": {
        "en": "🏦 Set up Bankroll",
        "es": "🏦 Configurar mi Banca",
        "pt": "🏦 Configurar Banca",
        "fr": "🏦 Configurer Capital",
        "de": "🏦 Bankroll Einrichten",
    },
    "menu_recent_picks": {
        "en": "📋 Recent Picks",
        "es": "📋 Últimos Picks",
        "pt": "📋 Últimos Palpites",
        "fr": "📋 Derniers Pronos",
        "de": "📋 Neueste Tipps",
    },
    "menu_help": {
        "en": "ℹ️ How it works",
        "es": "ℹ️ ¿Cómo funciona?",
        "pt": "ℹ️ Como funciona",
        "fr": "ℹ️ Comment ça marche",
        "de": "ℹ️ Wie es funktioniert",
    },
    "menu_settings": {
        "en": "⚙️ Settings / Language",
        "es": "⚙️ Ajustes / Idioma",
        "pt": "⚙️ Configurações / Idioma",
        "fr": "⚙️ Paramètres / Langue",
        "de": "⚙️ Einstellungen / Sprache",
    },
    "menu_back": {
        "en": "🔙 Back to Menu",
        "es": "🔙 Volver al Menú",
        "pt": "🔙 Voltar ao Menu",
        "fr": "🔙 Retour au Menu",
        "de": "🔙 Zurück zum Menü",
    },

    # ── Pick Messaging & Labels ──
    "pick_new_header": {
        "en": "🏆 *NEW PICK — Premium Sports Picks*",
        "es": "🏆 *NUEVO PICK — Picks Deportivos Premium*",
        "pt": "🏆 *NOVO PALPITE — Palpites Esportivos Premium*",
        "fr": "🏆 *NOUVEAU PRONO — Pronostics Sportifs Premium*",
        "de": "🏆 *NEUER TIPP — Premium Sportwetten*",
    },
    "pick_odds_conf": {
        "en": "📊 Odds: *{odds:.2f}*  |  Tipster Confidence: *{confidence:.0f}%*",
        "es": "📊 Cuota: *{odds:.2f}*  |  Confianza del tipster: *{confidence:.0f}%*",
        "pt": "📊 Cotação: *{odds:.2f}*  |  Confiança do tipster: *{confidence:.0f}%*",
        "fr": "📊 Cote : *{odds:.2f}*  |  Confiance tipster : *{confidence:.0f}%*",
        "de": "📊 Quote: *{odds:.2f}*  |  Vertrauen des Tipsters: *{confidence:.0f}%*",
    },
    "pick_suggestion_for_bankroll": {
        "en": "💰 *Bet suggestion for your bankroll ({currency_symbol}{bankroll:,.2f} {currency_code}):*",
        "es": "💰 *Sugerencia para tu banca ({currency_symbol}{bankroll:,.2f} {currency_code}):*",
        "pt": "💰 *Sugestão para sua banca ({currency_symbol}{bankroll:,.2f} {currency_code}):*",
        "fr": "💰 *Suggestion pour votre capital ({currency_symbol}{bankroll:,.2f} {currency_code}) :*",
        "de": "💰 *Empfehlung für Ihre Bankroll ({currency_symbol}{bankroll:,.2f} {currency_code}):*",
    },
    "risk_low": {
        "en": "🟢 Low risk",
        "es": "🟢 Bajo riesgo",
        "pt": "🟢 Baixo risco",
        "fr": "🟢 Faible risque",
        "de": "🟢 Niedriges Risiko",
    },
    "risk_medium": {
        "en": "🟡 Medium risk",
        "es": "🟡 Medio riesgo",
        "pt": "🟡 Médio risco",
        "fr": "🟡 Risque moyen",
        "de": "🟡 Mittleres Risiko",
    },
    "risk_high": {
        "en": "🔴 High risk",
        "es": "🔴 Alto riesgo",
        "pt": "🔴 Alto risco",
        "fr": "🔴 Risque élevé",
        "de": "🔴 Hohes Risiko",
    },
    "risk_no_bet": {
        "en": "_Do not bet (no value at this level)_",
        "es": "_No apostar (sin ventaja en este nivel)_",
        "pt": "_Não apostar (sem valor neste nível)_",
        "fr": "_Ne pas parier (pas de valeur à ce niveau)_",
        "de": "_Nicht wetten (kein Value auf diesem Niveau)_",
    },
    "potential_profit": {
        "en": "  ↳ Potential profit: {currency_symbol}{amount:,.2f}",
        "es": "  ↳ Ganancia potencial: {currency_symbol}{amount:,.2f}",
        "pt": "  ↳ Lucro potencial: {currency_symbol}{amount:,.2f}",
        "fr": "  ↳ Gain potentiel : {currency_symbol}{amount:,.2f}",
        "de": "  ↳ Möglicher Gewinn: {currency_symbol}{amount:,.2f}",
    },

    # ── Settlement Result ──
    "result_header": {
        "en": "{emoji} *Pick Result*",
        "es": "{emoji} *Resultado del Pick*",
        "pt": "{emoji} *Resultado do Palpite*",
        "fr": "{emoji} *Résultat du Prono*",
        "de": "{emoji} *Ergebnis des Tipps*",
    },
    "result_won": {
        "en": "*WON* — +{currency_symbol}{profit:,.2f}",
        "es": "*GANADO* — +{currency_symbol}{profit:,.2f}",
        "pt": "*GANHOU* — +{currency_symbol}{profit:,.2f}",
        "fr": "*GAGNÉ* — +{currency_symbol}{profit:,.2f}",
        "de": "*GEWONNEN* — +{currency_symbol}{profit:,.2f}",
    },
    "result_lost": {
        "en": "*LOST* — -{currency_symbol}{loss:,.2f}",
        "es": "*PERDIDO* — -{currency_symbol}{loss:,.2f}",
        "pt": "*PERDEU* — -{currency_symbol}{loss:,.2f}",
        "fr": "*PERDU* — -{currency_symbol}{loss:,.2f}",
        "de": "*VERLOREN* — -{currency_symbol}{loss:,.2f}",
    },
    "result_bankroll_updated": {
        "en": "🏦 *Your updated bankroll:*\n  Before: {currency_symbol}{old_b:,.2f}\n  Change: {sign}{currency_symbol}{change:,.2f}\n  *Now: {currency_symbol}{new_b:,.2f}*",
        "es": "🏦 *Tu banca actualizada:*\n  Antes: {currency_symbol}{old_b:,.2f}\n  Cambio: {sign}{currency_symbol}{change:,.2f}\n  *Ahora: {currency_symbol}{new_b:,.2f}*",
        "pt": "🏦 *Sua banca atualizada:*\n  Antes: {currency_symbol}{old_b:,.2f}\n  Mudança: {sign}{currency_symbol}{change:,.2f}\n  *Agora: {currency_symbol}{new_b:,.2f}*",
        "fr": "🏦 *Votre capital mis à jour :*\n  Avant : {currency_symbol}{old_b:,.2f}\n  Changement : {sign}{currency_symbol}{change:,.2f}\n  *Maintenant : {currency_symbol}{new_b:,.2f}*",
        "de": "🏦 *Ihre aktualisierte Bankroll:*\n  Vorher: {currency_symbol}{old_b:,.2f}\n  Änderung: {sign}{currency_symbol}{change:,.2f}\n  *Jetzt: {currency_symbol}{new_b:,.2f}*",
    },

    # ── Ajustes / Settings Menu ──
    "settings_title": {
        "en": (
            "⚙️ *Settings / User Preferences*\n\n"
            "📍 *Country:* {country_name} {flag}\n"
            "🗣️ *Language:* {lang_name}\n"
            "💰 *Currency:* {currency_code} ({currency_symbol})\n\n"
            "Choose an option below to update your preferences:"
        ),
        "es": (
            "⚙️ *Ajustes y Preferencias de Usuario*\n\n"
            "📍 *País:* {country_name} {flag}\n"
            "🗣️ *Idioma:* {lang_name}\n"
            "💰 *Moneda:* {currency_code} ({currency_symbol})\n\n"
            "Selecciona una opción a continuación para modificar tu configuración:"
        ),
        "pt": (
            "⚙️ *Configurações e Preferências*\n\n"
            "📍 *País:* {country_name} {flag}\n"
            "🗣️ *Idioma:* {lang_name}\n"
            "💰 *Moeda:* {currency_code} ({currency_symbol})\n\n"
            "Escolha uma opção abaixo para atualizar suas preferências:"
        ),
        "fr": (
            "⚙️ *Paramètres et Préférences*\n\n"
            "📍 *Pays :* {country_name} {flag}\n"
            "🗣️ *Langue :* {lang_name}\n"
            "💰 *Devise :* {currency_code} ({currency_symbol})\n\n"
            "Choisissez une option ci-dessous pour modifier vos préférences :"
        ),
        "de": (
            "⚙️ *Einstellungen & Präferenzen*\n\n"
            "📍 *Land:* {country_name} {flag}\n"
            "🗣️ *Sprache:* {lang_name}\n"
            "💰 *Währung:* {currency_code} ({currency_symbol})\n\n"
            "Wählen Sie eine Option, um Ihre Einstellungen zu ändern:"
        ),
    },
    "btn_change_country": {
        "en": "🌍 Change Country",
        "es": "🌍 Cambiar País",
        "pt": "🌍 Mudar País",
        "fr": "🌍 Changer de Pays",
        "de": "🌍 Land Ändern",
    },
    "btn_change_language": {
        "en": "🗣️ Change Language",
        "es": "🗣️ Cambiar Idioma",
        "pt": "🗣️ Mudar Idioma",
        "fr": "🗣️ Changer de Langue",
        "de": "🗣️ Sprache Ändern",
    },

    # ── Errores y Estados ──
    "err_bankroll_not_set": {
        "en": "⚠️ Bankroll not set yet.\nUse menu to set it up.",
        "es": "⚠️ Banca no configurada aún.\nUsa el menú para configurarla.",
        "pt": "⚠️ Banca ainda não configurada.\nUse o menu para configurar.",
        "fr": "⚠️ Capital non configuré.\nUtilisez le menu pour le définir.",
        "de": "⚠️ Bankroll noch nicht eingerichtet.\nNutzen Sie das Menü.",
    },
    "err_user_not_found": {
        "en": "❌ User not found. Use /start.",
        "es": "❌ Usuario no encontrado. Usa /start.",
        "pt": "❌ Usuário não encontrado. Use /start.",
        "fr": "❌ Utilisateur introuvable. Utilisez /start.",
        "de": "❌ Benutzer nicht gefunden. Nutzen Sie /start.",
    },
    "info_no_picks_published": {
        "en": "ℹ️ No picks published yet.",
        "es": "ℹ️ Aún no hay picks publicados.",
        "pt": "ℹ️ Nenhum palpite publicado ainda.",
        "fr": "ℹ️ Aucun pronostic publié pour le moment.",
        "de": "ℹ️ Noch keine Tipps veröffentlicht.",
    },

    # ── Dashboard Mi Banca ──
    "dashboard_title": {
        "en": "🏦 *Dashboard*\n",
        "es": "🏦 *Panel de Mi Banca*\n",
        "pt": "🏦 *Painel da Banca*\n",
        "fr": "🏦 *Tableau de bord*\n",
        "de": "🏦 *Dashboard*\n",
    },
    "dashboard_initial": {
        "en": "💰 Initial: *{currency_symbol}{initial:,.2f} {currency_code}*\n",
        "es": "💰 Inicial: *{currency_symbol}{initial:,.2f} {currency_code}*\n",
        "pt": "💰 Inicial: *{currency_symbol}{initial:,.2f} {currency_code}*\n",
        "fr": "💰 Initial : *{currency_symbol}{initial:,.2f} {currency_code}*\n",
        "de": "💰 Start: *{currency_symbol}{initial:,.2f} {currency_code}*\n",
    },
    "dashboard_current": {
        "en": "💵 Current: *{currency_symbol}{current:,.2f} {currency_code}*\n",
        "es": "💵 Actual: *{currency_symbol}{current:,.2f} {currency_code}*\n",
        "pt": "💵 Atual: *{currency_symbol}{current:,.2f} {currency_code}*\n",
        "fr": "💵 Actuel : *{currency_symbol}{current:,.2f} {currency_code}*\n",
        "de": "💵 Aktuell: *{currency_symbol}{current:,.2f} {currency_code}*\n",
    },
    "dashboard_growth": {
        "en": "📊 Growth:  *{growth_sign}{growth:.1f}%*\n\n",
        "es": "📊 Crecimiento: *{growth_sign}{growth:.1f}%*\n\n",
        "pt": "📊 Crescimento: *{growth_sign}{growth:.1f}%*\n\n",
        "fr": "📊 Croissance : *{growth_sign}{growth:.1f}%*\n\n",
        "de": "📊 Wachstum: *{growth_sign}{growth:.1f}%*\n\n",
    },
    "dashboard_picks_history": {
        "en": "📋 *Picks History*\n\n",
        "es": "📋 *Historial de Picks*\n\n",
        "pt": "📋 *Histórico de Palpites*\n\n",
        "fr": "📋 *Historique des Pronos*\n\n",
        "de": "📋 *Tipp-Historie*\n\n",
    },
    "dashboard_received": {
        "en": "📨 Received:  *{received}*\n",
        "es": "📨 Recibidos:  *{received}*\n",
        "pt": "📨 Recebidos:  *{received}*\n",
        "fr": "📨 Reçus :  *{received}*\n",
        "de": "📨 Erhalten:  *{received}*\n",
    },
    "dashboard_settled": {
        "en": "🏁 Settled:   *{settled}*\n",
        "es": "🏁 Resueltos:  *{settled}*\n",
        "pt": "🏁 Resolvidos:  *{settled}*\n",
        "fr": "🏁 Terminés :  *{settled}*\n",
        "de": "🏁 Abgerechnet: *{settled}*\n",
    },
    "dashboard_won": {
        "en": "✅ Won:       *{won}*\n",
        "es": "✅ Ganados:    *{won}*\n",
        "pt": "✅ Ganhos:     *{won}*\n",
        "fr": "✅ Gagnés :    *{won}*\n",
        "de": "✅ Gewonnen:   *{won}*\n",
    },
    "dashboard_lost": {
        "en": "❌ Lost:      *{lost}*\n",
        "es": "❌ Perdidos:   *{lost}*\n",
        "pt": "❌ Perdidos:   *{lost}*\n",
        "fr": "❌ Perdus :    *{lost}*\n",
        "de": "❌ Verloren:   *{lost}*\n",
    },
    "dashboard_winrate": {
        "en": "🎯 Win rate:  *{win_rate:.1f}%*\n\n",
        "es": "🎯 Acierto:    *{win_rate:.1f}%*\n\n",
        "pt": "🎯 Taxa Acerto:*{win_rate:.1f}%*\n\n",
        "fr": "🎯 Réussite : *{win_rate:.1f}%*\n\n",
        "de": "🎯 Erfolgsquote:*{win_rate:.1f}%*\n\n",
    },
    "dashboard_performance": {
        "en": "💹 *Performance*\n\n",
        "es": "💹 *Rendimiento*\n\n",
        "pt": "💹 *Desempenho*\n\n",
        "fr": "💹 *Performances*\n\n",
        "de": "💹 *Performance*\n\n",
    },
    "dashboard_roi": {
        "en": "{roi_emoji} ROI: *{roi_sign}{roi:.1f}%*\n",
        "es": "{roi_emoji} ROI: *{roi_sign}{roi:.1f}%*\n",
        "pt": "{roi_emoji} ROI: *{roi_sign}{roi:.1f}%*\n",
        "fr": "{roi_emoji} ROI : *{roi_sign}{roi:.1f}%*\n",
        "de": "{roi_emoji} ROI: *{roi_sign}{roi:.1f}%*\n",
    },
    "dashboard_profit": {
        "en": "💲 Profit: *{profit_sign}{currency_symbol}{profit:,.2f} {currency_code}*\n",
        "es": "💲 Beneficio: *{profit_sign}{currency_symbol}{profit:,.2f} {currency_code}*\n",
        "pt": "💲 Lucro: *{profit_sign}{currency_symbol}{profit:,.2f} {currency_code}*\n",
        "fr": "💲 Profit : *{profit_sign}{currency_symbol}{profit:,.2f} {currency_code}*\n",
        "de": "💲 Gewinn: *{profit_sign}{currency_symbol}{profit:,.2f} {currency_code}*\n",
    },
    "dashboard_wagered": {
        "en": "📦 Total Wagered: *{currency_symbol}{total_wagered:,.2f} {currency_code}*\n",
        "es": "📦 Total Apostado: *{currency_symbol}{total_wagered:,.2f} {currency_code}*\n",
        "pt": "📦 Total Apostado: *{currency_symbol}{total_wagered:,.2f} {currency_code}*\n",
        "fr": "📦 Total Mises : *{currency_symbol}{total_wagered:,.2f} {currency_code}*\n",
        "de": "📦 Einsatz gesamt: *{currency_symbol}{total_wagered:,.2f} {currency_code}*\n",
    },

    # ── Picks Recientes ──
    "recent_picks_title": {
        "en": "📋 *Recent Picks*\n\n",
        "es": "📋 *Picks Recientes*\n\n",
        "pt": "📋 *Palpites Recentes*\n\n",
        "fr": "📋 *Pronostics Récents*\n\n",
        "de": "📋 *Neueste Tipps*\n\n",
    },
    "pick_status_win": {
        "en": "WIN", "es": "GANADO", "pt": "GANHOU", "fr": "GAGNÉ", "de": "GEWONNEN"
    },
    "pick_status_loss": {
        "en": "LOSS", "es": "PERDIDO", "pt": "PERDEU", "fr": "PERDU", "de": "VERLOREN"
    },
    "pick_status_pending": {
        "en": "Pending", "es": "Pendiente", "pt": "Pendente", "fr": "En attente", "de": "Ausstehend"
    },
    "recent_pick_item": {
        "en": "*#{id}* {icon} {status}\n  📋 {desc}\n  📊 @{odds:.2f} | Conf: {conf:.0f}%\n",
        "es": "*#{id}* {icon} {status}\n  📋 {desc}\n  📊 @{odds:.2f} | Conf: {conf:.0f}%\n",
        "pt": "*#{id}* {icon} {status}\n  📋 {desc}\n  📊 @{odds:.2f} | Conf: {conf:.0f}%\n",
        "fr": "*#{id}* {icon} {status}\n  📋 {desc}\n  📊 @{odds:.2f} | Conf: {conf:.0f}%\n",
        "de": "*#{id}* {icon} {status}\n  📋 {desc}\n  📊 @{odds:.2f} | Conf: {conf:.0f}%\n",
    },

    # ── Ayuda ──
    "help_text": {
        "en": (
            "📖 *Kelly Criterion System*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "This bot uses the *Kelly Criterion* formula to calculate optimal stake amounts for each pick based on your bankroll.\n\n"
            "📐 *Formula:*\n"
            "`f* = (b·p − q) / b`\n\n"
            "🟢 *Low Risk* — ¼ Kelly (max 3% bankroll)\n"
            "🟡 *Medium Risk* — ½ Kelly (max 5% bankroll)\n"
            "🔴 *High Risk* — Full Kelly (max 8% bankroll)\n\n"
            "⚡ If expected value is negative, system suggests 0."
        ),
        "es": (
            "📖 *Sistema de Criterio de Kelly*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Este bot utiliza la fórmula del *Criterio de Kelly* para calcular el monto óptimo a apostar en cada pick según tu banca.\n\n"
            "📐 *Fórmula:*\n"
            "`f* = (b·p − q) / b`\n\n"
            "🟢 *Bajo Riesgo* — ¼ Kelly (máx 3% de la banca)\n"
            "🟡 *Riesgo Medio* — ½ Kelly (máx 5% de la banca)\n"
            "🔴 *Alto Riesgo* — Kelly Completo (máx 8% de la banca)\n\n"
            "⚡ Si el valor esperado es negativo, el sistema sugiere 0."
        ),
        "pt": (
            "📖 *Sistema de Critério de Kelly*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Este bot usa a fórmula do *Critério de Kelly* para calcular o valor ideal de aposta para cada palpite com base na sua banca.\n\n"
            "📐 *Fórmula:*\n"
            "`f* = (b·p − q) / b`\n\n"
            "🟢 *Baixo Risco* — ¼ Kelly (máx 3% da banca)\n"
            "🟡 *Risco Médio* — ½ Kelly (máx 5% da banca)\n"
            "🔴 *Alto Risco* — Kelly Completo (máx 8% da banca)\n\n"
            "⚡ Se o valor esperado for negativo, o sistema sugere 0."
        ),
        "fr": (
            "📖 *Système du Critère de Kelly*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Ce bot utilise la formule du *Critère de Kelly* pour calculer le montant de mise optimal pour chaque prono en fonction de votre capital.\n\n"
            "📐 *Formule :*\n"
            "`f* = (b·p − q) / b`\n\n"
            "🟢 *Faible Risque* — ¼ Kelly (max 3% du capital)\n"
            "🟡 *Risque Moyen* — ½ Kelly (max 5% du capital)\n"
            "🔴 *Risque Élevé* — Kelly Complet (max 8% du capital)\n\n"
            "⚡ Si la valeur attendue est négative, le système suggère 0."
        ),
        "de": (
            "📖 *Kelly-Kriterium System*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Dieser Bot verwendet die *Kelly-Kriterium* Formel, um den optimalen Einsatz für jeden Tipp basierend auf Ihrer Bankroll zu berechnen.\n\n"
            "📐 *Formel:*\n"
            "`f* = (b·p − q) / b`\n\n"
            "🟢 *Niedriges Risiko* — ¼ Kelly (max. 3% Bankroll)\n"
            "🟡 *Mittleres Risiko* — ½ Kelly (max. 5% Bankroll)\n"
            "🔴 *Hohes Risiko* — Volles Kelly (max. 8% Bankroll)\n\n"
            "⚡ Wenn der Erwartungswert negativ ist, schlägt das System 0 vor."
        ),
    },

    # ── Sportbooks — Casas de Apuestas ──
    "menu_sportbooks": {
        "en": "🏦 Sportsbooks",
        "es": "🏦 Casas de Apuestas",
        "pt": "🏦 Casas de Apostas",
        "fr": "🏦 Maisons de Paris",
        "de": "🏦 Sportwettenanbieter",
    },
    "sb_select_country_title": {
        "en": "🌍 *Sportsbooks by Country*\n\nSelect a country to see the available betting houses:",
        "es": "🌍 *Casas de Apuestas por País*\n\nSelecciona un país para ver las casas de apuestas disponibles:",
        "pt": "🌍 *Casas de Apostas por País*\n\nSelecione um país para ver as casas disponíveis:",
        "fr": "🌍 *Maisons de Paris par Pays*\n\nSélectionnez un pays pour voir les maisons disponibles :",
        "de": "🌍 *Sportwettenanbieter nach Land*\n\nWählen Sie ein Land, um verfügbare Anbieter zu sehen:",
    },
    "sb_list_country_title": {
        "en": "🏦 *Sportsbooks — {country_name} {flag}*\n\n📋 Here are the available bookmakers in your country. Tap to register:",
        "es": "🏦 *Casas de Apuestas — {country_name} {flag}*\n\n📋 Aquí tienes las casas de apuestas disponibles en tu país. Toca para registrarte:",
        "pt": "🏦 *Casas de Apostas — {region_name}*\n\n📋 {count} casas disponíveis na sua região.\nToque em uma para ver detalhes e se registrar:\n",
        "fr": "🏦 *Maisons de Paris — {country_name} {flag}*\n\n📋 Voici les maisons de paris disponibles dans votre pays. Appuyez pour vous inscrire :",
        "de": "🏦 *Sportwettenanbieter — {country_name} {flag}*\n\n📋 Hier sind die in Ihrem Land verfügbaren Anbieter. Tippen Sie zur Registrierung:",
    },
    "sb_detail_text": {
        "en": "{emoji} *{name}*\n📍 Region: {region_name}\n\n{desc}\n\n_Tap the button below to create your account:_",
        "es": "{emoji} *{name}*\n📍 Región: {region_name}\n\n{desc}\n\n_Toca el botón de abajo para crear tu cuenta:_",
        "pt": "{emoji} *{name}*\n📍 Região: {region_name}\n\n{desc}\n\n_Toque no botão abaixo para criar sua conta:_",
        "fr": "{emoji} *{name}*\n📍 Région : {region_name}\n\n{desc}\n\n_Appuyez sur le bouton ci-dessous pour créer votre compte :_",
        "de": "{emoji} *{name}*\n📍 Region: {region_name}\n\n{desc}\n\n_Tippen Sie auf die Schaltfläche unten, um Ihr Konto zu erstellen:_",
    },
    "sb_register_btn": {
        "en": "🔗 Register Now →",
        "es": "🔗 Registrarse Ahora →",
        "pt": "🔗 Registrar Agora →",
        "fr": "🔗 S'inscrire Maintenant →",
        "de": "🔗 Jetzt Registrieren →",
    },
    "sb_back_to_list": {
        "en": "← Back to list",
        "es": "← Volver a la lista",
        "pt": "← Voltar à lista",
        "fr": "← Retour à la liste",
        "de": "← Zurück zur Liste",
    },
    "sb_change_region": {
        "en": "🌍 Change Region",
        "es": "🌍 Cambiar Región",
        "pt": "🌍 Mudar Região",
        "fr": "🌍 Changer de Région",
        "de": "🌍 Region Ändern",
    },

    # ── Live Picks ──
    "menu_live": {
        "en": "📡 Live Picks ⭐",
        "es": "📡 Picks en Vivo ⭐",
        "pt": "📡 Picks ao Vivo ⭐",
        "fr": "📡 Pronos Live ⭐",
        "de": "📡 Live-Tipps ⭐",
    },
    "live_status_active": {
        "en": (
            "📡 *Live Picks — Active Subscription* ⭐\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "✅ Your subscription is *active*.\n\n"
            "You will receive:\n"
            "• 🔔 Real-time picks 24/7\n"
            "• 📊 Bankroll suggestions (Kelly)\n"
            "• ⚡ Urgent alerts for live events\n\n"
            "_Thank you for being part of the LuckyBot Live community! 🏆_"
        ),
        "es": (
            "📡 *Live Picks — Suscripción Activa* ⭐\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "✅ Tu suscripción está *activa*.\n\n"
            "Recibirás:\n"
            "• 🔔 Picks en tiempo real 24/7\n"
            "• 📊 Sugerencias de banca (Kelly)\n"
            "• ⚡ Alertas urgentes de eventos en vivo\n\n"
            "_¡Gracias por ser parte de la comunidad LuckyBot Live! 🏆_"
        ),
        "pt": (
            "📡 *Live Picks — Assinatura Ativa* ⭐\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "✅ Sua assinatura está *ativa*.\n\n"
            "Você receberá:\n"
            "• 🔔 Palpites em tempo real 24/7\n"
            "• 📊 Sugestões de banca (Kelly)\n"
            "• ⚡ Alertas urgentes de eventos ao vivo\n\n"
            "_Obrigado por fazer parte da comunidade LuckyBot Live! 🏆_"
        ),
        "fr": (
            "📡 *Live Picks — Abonnement Actif* ⭐\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "✅ Votre abonnement est *actif*.\n\n"
            "Vous recevrez :\n"
            "• 🔔 Pronos en temps réel 24h/24\n"
            "• 📊 Suggestions de capital (Kelly)\n"
            "• ⚡ Alertes urgentes sur les événements en direct\n\n"
            "_Merci de faire partie de la communauté LuckyBot Live ! 🏆_"
        ),
        "de": (
            "📡 *Live-Tipps — Aktives Abonnement* ⭐\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "✅ Ihr Abonnement ist *aktiv*.\n\n"
            "Sie erhalten:\n"
            "• 🔔 Echtzeit-Tipps 24/7\n"
            "• 📊 Bankroll-Empfehlungen (Kelly)\n"
            "• ⚡ Dringende Warnungen für Live-Events\n\n"
            "_Danke, dass Sie Teil der LuckyBot Live-Community sind! 🏆_"
        ),
    },
    "live_status_inactive": {
        "en": (
            "📡 *Live Picks — Premium Access*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔒 You don't have an active subscription yet.\n\n"
            "With **Live Picks** you get:\n"
            "• ⚡ Real-time picks 24/7\n"
            "• 📊 Personalized Kelly bankroll suggestions\n"
            "• 🏆 Exclusive community access\n"
            "• 🔔 Immediate alerts for live events\n\n"
            f"💫 *Price: {{stars}} ⭐ Telegram Stars*\n\n"
            "_Tap below to activate your subscription:_"
        ),
        "es": (
            "📡 *Live Picks — Acceso Premium*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔒 Aún no tienes una suscripción activa.\n\n"
            "Con **Live Picks** obtienes:\n"
            "• ⚡ Picks en tiempo real 24/7\n"
            "• 📊 Sugerencias Kelly de banca personalizadas\n"
            "• 🏆 Acceso exclusivo a la comunidad\n"
            "• 🔔 Alertas inmediatas de eventos en vivo\n\n"
            f"💫 *Precio: {{stars}} ⭐ Telegram Stars*\n\n"
            "_Toca abajo para activar tu suscripción:_"
        ),
        "pt": (
            "📡 *Live Picks — Acesso Premium*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔒 Você ainda não tem uma assinatura ativa.\n\n"
            "Com **Live Picks** você recebe:\n"
            "• ⚡ Palpites em tempo real 24/7\n"
            "• 📊 Sugestões Kelly de banca personalizadas\n"
            "• 🏆 Acesso exclusivo à comunidade\n"
            "• 🔔 Alertas imediatos de eventos ao vivo\n\n"
            f"💫 *Preço: {{stars}} ⭐ Telegram Stars*\n\n"
            "_Toque abaixo para ativar sua assinatura:_"
        ),
        "fr": (
            "📡 *Live Picks — Accès Premium*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔒 Vous n'avez pas encore d'abonnement actif.\n\n"
            "Avec **Live Picks** vous bénéficiez de :\n"
            "• ⚡ Pronos en temps réel 24h/24\n"
            "• 📊 Suggestions Kelly personnalisées\n"
            "• 🏆 Accès exclusif à la communauté\n"
            "• 🔔 Alertes immédiates sur les événements en direct\n\n"
            f"💫 *Prix : {{stars}} ⭐ Telegram Stars*\n\n"
            "_Appuyez ci-dessous pour activer votre abonnement :_"
        ),
        "de": (
            "📡 *Live-Tipps — Premium-Zugang*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔒 Sie haben noch kein aktives Abonnement.\n\n"
            "Mit **Live-Tipps** erhalten Sie:\n"
            "• ⚡ Echtzeit-Tipps 24/7\n"
            "• 📊 Personalisierte Kelly-Bankroll-Empfehlungen\n"
            "• 🏆 Exklusiver Community-Zugang\n"
            "• 🔔 Sofortige Warnungen für Live-Events\n\n"
            f"💫 *Preis: {{stars}} ⭐ Telegram Stars*\n\n"
            "_Tippen Sie unten, um Ihr Abonnement zu aktivieren:_"
        ),
    },
    "live_subscribe_btn": {
        "en": "⭐ Subscribe for {stars} Stars",
        "es": "⭐ Suscribirse por {stars} Stars",
        "pt": "⭐ Assinar por {stars} Stars",
        "fr": "⭐ S'abonner pour {stars} Stars",
        "de": "⭐ Abonnieren für {stars} Stars",
    },
    "live_already_subscribed": {
        "en": "✅ You already have an active Live Picks subscription!",
        "es": "✅ ¡Ya tienes una suscripción Live Picks activa!",
        "pt": "✅ Você já tem uma assinatura Live Picks activa!",
        "fr": "✅ Vous avez déjà un abonnement Live Picks actif !",
        "de": "✅ Sie haben bereits ein aktives Live-Tipps-Abonnement!",
    },
    "welcome_rules_text": {
        "es": "👋 *¡Bienvenido a LuckyBoy Picks!* 🏆\n\nAquí tienes las reglas de oro para seguir:\n\n1️⃣ *Gestión de Banca Estricta:* Utiliza siempre el sistema de Criterio de Kelly que calcula el bot para evitar quemar tu banca.\n2️⃣ *Enfoque a Largo Plazo:* Las apuestas son una inversión de mediano a largo plazo. No te dejes llevar por una racha corta.\n3️⃣ *Mantén la Disciplina:* No aumentes los montos de apuesta recomendados de forma impulsiva.\n4️⃣ *Cashout Inteligente:* Usa el botón de Cashout cuando consideres oportuno asegurar tus ganancias o recortar pérdidas.\n\n_Configura tus preferencias a continuación para comenzar._",
        "en": "👋 *Welcome to LuckyBoy Picks!* 🏆\n\nHere are the golden rules to follow:\n\n1️⃣ *Strict Bankroll Management:* Always use the Kelly Criterion system calculated by the bot to avoid burning your bankroll.\n2️⃣ *Long-Term Focus:* Betting is a medium to long-term investment. Don't be driven by a short streak.\n3️⃣ *Maintain Discipline:* Do not impulsively increase recommended bet amounts.\n4️⃣ *Smart Cashout:* Use the Cashout button when you see fit to secure profits or cut losses.\n\n_Configure your preferences below to get started._",
        "pt": "👋 *Bem-vindo ao LuckyBoy Picks!* 🏆\n\nAqui estão as regras de ouro a seguir:\n\n1️⃣ *Gestão de Banca Estrita:* Sempre use o sistema do Critério de Kelly calculado pelo bot para evitar queimar sua banca.\n2️⃣ *Foco a Longo Prazo:* As apostas são um investimento de médio a longo prazo. Não se deixe levar por uma sequência curta.\n3️⃣ *Mantenha a Disciplina:* Não aumente impulsivamente os valores de aposta recomendados.\n4️⃣ *Cashout Inteligente:* Use o botão de Cashout quando achar adequado para garantir lucros ou reduzir perdas.\n\n_Configure suas preferências abaixo para começar._",
        "fr": "👋 *Bienvenue sur LuckyBoy Picks !* 🏆\n\nVoici les règles d'or à suivre :\n\n1️⃣ *Gestion de Capital Stricte :* Utilisez toujours le système du Critère de Kelly calculé par le bot pour éviter de brûler votre capital.\n2️⃣ *Vision à Long Terme :* Les paris sont un investissement à moyen/long terme. Ne vous laissez pas emporter par une série courte.\n3️⃣ *Gardez la Discipline :* N'y augmentez pas impulsivement les montos de paris recommandés.\n4️⃣ *Cashout Intelligent :* Utilisez le bouton Cashout pour sécuriser vos gains ou limiter les pertes.\n\n_Configurez vos préférences ci-dessous pour commencer._",
        "de": "👋 *Willkommen bei LuckyBoy Picks!* 🏆\n\nHier sind die goldenen Regeln, die Sie befolgen sollten:\n\n1️⃣ *Strikte Bankroll-Verwaltung:* Nutzen Sie immer das vom Bot berechnete Kelly-Kriterium, um den Verlust Ihrer Bankroll zu vermeiden.\n2️⃣ *Langfristiger Fokus:* Wetten ist eine mittelfristige bis langfristige Investition. Lassen Sie sich nicht von einer kurzen Serie leiten.\n3️⃣ *Disziplin wahren:* Erhöhen Sie nicht impulsiv die empfohlenen Wettbeträge.\n4️⃣ *Intelligentes Cashout:* Nutzen Sie den Cashout-Button, um Gewinne zu sichern oder Verluste zu begrenzen.\n\n_Konfigurieren Sie unten Ihre Einstellungen, um zu starten._",
    },
    "livepicks_info_text": {
        "es": "⭐ *Acceso a LivePicks VIP* ⭐\n\nEsto es todo lo que te ofrecemos con nuestra suscripción VIP LivePicks:\n\n📊 *Gestión de Banca Personalizada:* Cálculo de montos automáticos usando el Criterio de Kelly.\n🕒 *Picks 24/7:* Pronósticos en vivo de alta calidad a cualquier hora del día.\n🎁 *Sorteos Exclusivos:* Sorteos regulares y premios para los miembros VIP.\n💰 *Cashback por pérdida:* Reembolso de pérdidas hasta un monto máximo para proteger tu banca.\n\n🪜 *Retos Escalera:* Retos progresivos especiales para multiplicar tu banca.\n\nPara desbloquear el acceso al canal VIP LivePicks, debes activar tu pase VIP.\n\n💳 *Precio:* {stars} ⭐ Estrellas",
        "en": "⭐ *LivePicks VIP Access* ⭐\n\nHere is what we offer with our VIP LivePicks subscription:\n\n📊 *Personalized Bankroll Management:* Automatic stake calculation using the Kelly Criterion.\n🕒 *24/7 Live Picks:* High-quality, real-time predictions around the clock.\n🎁 *Exclusive Giveaways:* Regular draws and bonuses for VIP members.\n💰 *Loss Cashback:* Up to a maximum amount to cover negative streaks.\n🪜 *Ladder Challenges:* Special progressive challenges to multiply your bankroll.\n\nTo unlock access to the VIP LivePicks channel, you must activate your VIP pass.\n\n💳 *Price:* {stars} ⭐ Stars",
        "pt": "⭐ *Acesso LivePicks VIP* ⭐\n\nIsto é o que oferecemos na nossa assinatura VIP LivePicks:\n\n📊 *Gestão de Banca Personalizada:* Cálculo automático de valores usando o Critério de Kelly.\n🕒 *Palpites 24/7:* Previsões ao vivo de alta qualidade a qualquer hora.\n🎁 *Sorteios Exclusivos:* Sorteios e prêmios regulares para membros VIP.\n💰 *Cashback por perda:* Reembolso de perdas até um valor máximo para proteger sua banca.\n\n🪜 *Desafios de Escada:* Desafios progressivos especiais para alavancar sua banca.\n\nPara desbloquear o acesso ao canal VIP LivePicks, você deve ativar seu passe VIP.\n\n💳 *Preço:* {stars} ⭐ Estrelas",
        "fr": "⭐ *Accès LivePicks VIP* ⭐\n\nVoici ce que nous offrons avec notre abonnement VIP LivePicks :\n\n📊 *Gestion de Capital Personnalisée :* Calcul automatique des mises avec le critère de Kelly.\n🕒 *Pronos 24/7 :* Prédictions en direct de haute qualité 24 heures sur 24.\n🎁 *Tirages au sort exclusifs :* Tirages et bonus réguliers pour les membres VIP.\n💰 *Cashback en cas de perte :* Remboursement des pertes jusqu'à un montant maximum pour protéger votre capital.\n🪜 *Défis Montante :* Défis progressifs spéciaux pour faire grimper votre capital.\n\nPour débloquer l'accès au canal VIP LivePicks, vous devez activer votre pass VIP.\n\n💳 *Prix :* {stars} ⭐ Stars",
        "de": "⭐ *LivePicks VIP Zugang* ⭐\n\nDas bieten wir Ihnen mit unserem VIP LivePicks Abonnement:\n\n📊 *Personalisiertes Bankroll-Management:* Berechnung der Einsätze nach dem Kelly-Kriterium.\n🕒 *24/7 Live-Tipps:* Hochwertige Echtzeit-Prognosen rund um die Uhr.\n🎁 *Exklusive Gewinnspiele:* Verlosungen und Boni für VIP-Mitglieder.\n💰 *Verlust-Cashback:* Rückerstattung bei Verlusten bis zu einem Höchstbetrag zum Schutz Ihrer Bankroll.\n🪜 *Leiter-Herausforderungen:* Spezielle progressive Challenges zur Vervielfachung Ihrer Bankroll.\n\nUm den VIP LivePicks Kanal freizuschalten, müssen Sie Ihren VIP-Pass aktivieren.\n\n💳 *Preis:* {stars} ⭐ Stars",
    },
    "btn_select_country_lang": {
        "es": "🌐 Seleccionar País e Idioma",
        "en": "🌐 Select Country and Language",
        "pt": "🌐 Selecionar País e Idioma",
        "fr": "🌐 Sélectionner Pays et Langue",
        "de": "🌐 Land und Sprache auswählen",
    },
    "btn_setup_region": {
        "es": "🌍 Configurar mi Región →",
        "en": "🌍 Set up my Region →",
        "pt": "🌍 Configurar minha Região →",
        "fr": "🌍 Configurer ma Région →",
        "de": "🌍 Meine Region einrichten →",
    },
    "btn_livepicks_access": {
        "es": "⭐ Acceso a LivePicks",
        "en": "⭐ Access to LivePicks",
        "pt": "⭐ Acesso ao LivePicks",
        "fr": "⭐ Accès aux LivePicks",
        "de": "⭐ LivePicks-Zugang",
    },
    "btn_luckyboy_channel": {
        "es": "📢 Canal LuckyBoy",
        "en": "📢 LuckyBoy Channel",
        "pt": "📢 Canal LuckyBoy",
        "fr": "📢 Canal LuckyBoy",
        "de": "📢 LuckyBoy-Kanal",
    },
    "btn_luckyboy_joined": {
        "es": "✅ Ya me uní al Canal",
        "en": "✅ Already joined the Channel",
        "pt": "✅ Já entrei no Canal",
        "fr": "✅ J'ai rejoint le canal",
        "de": "✅ Kanal bereits beigetreten",
    },
    "pick_no_bankroll_msg": {
        "es": "🏆 *NUEVO PICK — Picks Deportivos*\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n📋 {description}\n\n📊 Cuota: *{odds:.2f}*  |  Confianza del tipster: *{confidence:.0f}%*\n\n⚠️ _Configura tu banca para recibir sugerencias personalizadas de Kelly._\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n_🆔 Pick #{pick_id}_",
        "en": "🏆 *NEW PICK — Sports Picks*\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n📋 {description}\n\n📊 Odds: *{odds:.2f}*  |  Tipster Confidence: *{confidence:.0f}%*\n\n⚠️ _Set up your bankroll to receive personalized Kelly suggestions._\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n_🆔 Pick #{pick_id}_",
        "pt": "🏆 *NOVO PALPITE — Palpites Esportivos*\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n📋 {description}\n\n📊 Cotação: *{odds:.2f}*  |  Confiança do tipster: *{confidence:.0f}%*\n\n⚠️ _Configure sua banca para receber sugestões de Kelly personalizadas._\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n_🆔 Palpite #{pick_id}_",
        "fr": "🏆 *NOUVEAU PRONO — Pronostics Sportifs*\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n📋 {description}\n\n📊 Cote : *{odds:.2f}*  |  Confiance tipster : *{confidence:.0f}%*\n\n⚠️ _Configurez votre capital pour recevoir des suggestions Kelly personnalisées._\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n_🆔 Prono #{pick_id}_",
        "de": "🏆 *NEUER TIPP — Sportwetten*\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n📋 {description}\n\n📊 Quote: *{odds:.2f}*  |  Vertrauen des Tipsters: *{confidence:.0f}%*\n\n⚠️ _Richten Sie Ihre Bankroll ein, um personalisierte Kelly-Empfehlungen zu erhalten._\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n_🆔 Tipp #{pick_id}_",
    },
}


async def translate_text(text: str, target_lang: str) -> str:
    """
    Traduce el texto del pick al idioma destino usando deep_translator.
    Si el destino es español ('es'), devuelve el texto original.
    """
    if target_lang == "es":
        return text
    try:
        from deep_translator import GoogleTranslator
        lang_map = {"en": "en", "pt": "pt", "fr": "fr", "de": "de"}
        dest = lang_map.get(target_lang, "en")
        translated = GoogleTranslator(source="es", target=dest).translate(text)
        return translated or text
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"Error al traducir a '{target_lang}': {e}")
        return text


def get_string(lang: str, key: str, **kwargs) -> str:
    """
    Retorna la traducción para la clave dada en el idioma especificado.
    Si no existe la clave o el idioma, recurre a 'en' (o 'es').
    """
    if lang == "pt-BR":
        lang = "pt"
    entry = STRINGS.get(key, {})
    template = entry.get(lang) or entry.get("en") or entry.get("es") or f"[{key}]"
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


# ──────────────────────────────────────────────
# Teclados Inline Helper
# ──────────────────────────────────────────────

def build_country_keyboard() -> InlineKeyboardMarkup:
    from handlers.lucky import country_page
    return country_page()[1]


def build_language_keyboard() -> InlineKeyboardMarkup:
    """Construye el teclado inline para elegir Idioma de Preferencia (5 idiomas)."""
    rows = []
    for lang_code, info in LANGUAGES.items():
        rows.append([
            inline_button(
                f"{info['flag']} {info['name']}",
                callback_data=f"set_lang_{lang_code}"
            )
        ])
    return InlineKeyboardMarkup(rows)


def build_settings_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Construye el teclado del menú de Ajustes."""
    return InlineKeyboardMarkup([
        [
            inline_button(get_string(lang, "btn_change_country"), callback_data="settings_change_country"),
            inline_button(get_string(lang, "btn_change_language"), callback_data="settings_change_language"),
        ],
        [
            inline_button(get_string(lang, "menu_back"), callback_data="menu_principal"),
        ]
    ])


# ──────────────────────────────────────────────
# Casas de Apuestas por País
# ──────────────────────────────────────────────

from utils.lucky import REGIONS, SUBREGIONS, VIDEOS, directory, flag

for code, (name, currency) in REGIONS.items():
    COUNTRIES.setdefault(code, dict(name=name, flag=flag(code), currency_code=currency or "USD",
                                    currency_symbol=currency or "$"))
for code, (subcode, title) in SUBREGIONS.items():
    COUNTRIES[subcode] = dict(COUNTRIES[code], name=title)
LANGUAGES.update({key: {"name": row[1], "flag":"🌐"} for key,row in VIDEOS.items()})

def get_bookmakers_for_country(country_code: str) -> list[dict]:
    return directory(country_code)
