# api/countries_data.py
# Mapeo completo de países → moneda, idioma y bandera para la Mini App

COUNTRIES = {
    # ── LATAM ──────────────────────────────────────────────────────────────
    "PE": {"name": "Perú",            "flag": "🇵🇪", "currency_code": "PEN", "currency_symbol": "S/",   "language": "es"},
    "MX": {"name": "México",          "flag": "🇲🇽", "currency_code": "MXN", "currency_symbol": "$",    "language": "es"},
    "CO": {"name": "Colombia",        "flag": "🇨🇴", "currency_code": "COP", "currency_symbol": "$",    "language": "es"},
    "AR": {"name": "Argentina",       "flag": "🇦🇷", "currency_code": "ARS", "currency_symbol": "$",    "language": "es"},
    "CL": {"name": "Chile",           "flag": "🇨🇱", "currency_code": "CLP", "currency_symbol": "$",    "language": "es"},
    "EC": {"name": "Ecuador",         "flag": "🇪🇨", "currency_code": "USD", "currency_symbol": "$",    "language": "es"},
    "BO": {"name": "Bolivia",         "flag": "🇧🇴", "currency_code": "BOB", "currency_symbol": "Bs",   "language": "es"},
    "PY": {"name": "Paraguay",        "flag": "🇵🇾", "currency_code": "PYG", "currency_symbol": "₲",    "language": "es"},
    "UY": {"name": "Uruguay",         "flag": "🇺🇾", "currency_code": "UYU", "currency_symbol": "$U",   "language": "es"},
    "VE": {"name": "Venezuela",       "flag": "🇻🇪", "currency_code": "USD", "currency_symbol": "$",    "language": "es"},
    "GT": {"name": "Guatemala",       "flag": "🇬🇹", "currency_code": "GTQ", "currency_symbol": "Q",    "language": "es"},
    "HN": {"name": "Honduras",        "flag": "🇭🇳", "currency_code": "HNL", "currency_symbol": "L",    "language": "es"},
    "SV": {"name": "El Salvador",     "flag": "🇸🇻", "currency_code": "USD", "currency_symbol": "$",    "language": "es"},
    "NI": {"name": "Nicaragua",       "flag": "🇳🇮", "currency_code": "NIO", "currency_symbol": "C$",   "language": "es"},
    "CR": {"name": "Costa Rica",      "flag": "🇨🇷", "currency_code": "CRC", "currency_symbol": "₡",    "language": "es"},
    "PA": {"name": "Panamá",          "flag": "🇵🇦", "currency_code": "USD", "currency_symbol": "$",    "language": "es"},
    "DO": {"name": "Rep. Dominicana", "flag": "🇩🇴", "currency_code": "DOP", "currency_symbol": "RD$",  "language": "es"},
    "CU": {"name": "Cuba",            "flag": "🇨🇺", "currency_code": "CUP", "currency_symbol": "$",    "language": "es"},
    "BR": {"name": "Brasil",          "flag": "🇧🇷", "currency_code": "BRL", "currency_symbol": "R$",   "language": "pt"},

    # ── EUROPA ─────────────────────────────────────────────────────────────
    "ES": {"name": "España",          "flag": "🇪🇸", "currency_code": "EUR", "currency_symbol": "€",    "language": "es"},
    "GB": {"name": "United Kingdom",  "flag": "🇬🇧", "currency_code": "GBP", "currency_symbol": "£",    "language": "en"},
    "FR": {"name": "France",          "flag": "🇫🇷", "currency_code": "EUR", "currency_symbol": "€",    "language": "fr"},
    "DE": {"name": "Germany",         "flag": "🇩🇪", "currency_code": "EUR", "currency_symbol": "€",    "language": "de"},
    "IT": {"name": "Italy",           "flag": "🇮🇹", "currency_code": "EUR", "currency_symbol": "€",    "language": "en"},
    "PT": {"name": "Portugal",        "flag": "🇵🇹", "currency_code": "EUR", "currency_symbol": "€",    "language": "pt"},
    "NL": {"name": "Netherlands",     "flag": "🇳🇱", "currency_code": "EUR", "currency_symbol": "€",    "language": "en"},
    "BE": {"name": "Belgium",         "flag": "🇧🇪", "currency_code": "EUR", "currency_symbol": "€",    "language": "fr"},
    "SE": {"name": "Sweden",          "flag": "🇸🇪", "currency_code": "SEK", "currency_symbol": "kr",   "language": "en"},
    "NO": {"name": "Norway",          "flag": "🇳🇴", "currency_code": "NOK", "currency_symbol": "kr",   "language": "en"},
    "DK": {"name": "Denmark",         "flag": "🇩🇰", "currency_code": "DKK", "currency_symbol": "kr",   "language": "en"},
    "FI": {"name": "Finland",         "flag": "🇫🇮", "currency_code": "EUR", "currency_symbol": "€",    "language": "en"},
    "PL": {"name": "Poland",          "flag": "🇵🇱", "currency_code": "PLN", "currency_symbol": "zł",   "language": "en"},
    "RO": {"name": "Romania",         "flag": "🇷🇴", "currency_code": "RON", "currency_symbol": "lei",  "language": "en"},
    "GR": {"name": "Greece",          "flag": "🇬🇷", "currency_code": "EUR", "currency_symbol": "€",    "language": "en"},

    # ── NORTEAMÉRICA / OCEANÍA / ASIA ───────────────────────────────────────
    "US": {"name": "United States",   "flag": "🇺🇸", "currency_code": "USD", "currency_symbol": "$",    "language": "en"},
    "CA": {"name": "Canada",          "flag": "🇨🇦", "currency_code": "CAD", "currency_symbol": "$",    "language": "en"},
    "AU": {"name": "Australia",       "flag": "🇦🇺", "currency_code": "AUD", "currency_symbol": "$",    "language": "en"},
    "NZ": {"name": "New Zealand",     "flag": "🇳🇿", "currency_code": "NZD", "currency_symbol": "$",    "language": "en"},
    "NG": {"name": "Nigeria",         "flag": "🇳🇬", "currency_code": "NGN", "currency_symbol": "₦",    "language": "en"},
    "ZA": {"name": "South Africa",    "flag": "🇿🇦", "currency_code": "ZAR", "currency_symbol": "R",    "language": "en"},
    "KE": {"name": "Kenya",           "flag": "🇰🇪", "currency_code": "KES", "currency_symbol": "Ksh",  "language": "en"},
    "GH": {"name": "Ghana",           "flag": "🇬🇭", "currency_code": "GHS", "currency_symbol": "₵",    "language": "en"},

    # ── FALLBACK ───────────────────────────────────────────────────────────
    "OTHER": {"name": "Other / Otro", "flag": "🌍",  "currency_code": "USD", "currency_symbol": "$",    "language": "en"},
}

LANGUAGES = {
    "es": {"name": "Español",    "flag": "🇪🇸"},
    "en": {"name": "English",    "flag": "🇬🇧"},
    "pt": {"name": "Português",  "flag": "🇧🇷"},
    "fr": {"name": "Français",   "flag": "🇫🇷"},
    "de": {"name": "Deutsch",    "flag": "🇩🇪"},
}

def get_country(country_code: str) -> dict:
    """Retorna los datos del país o el fallback OTHER."""
    return COUNTRIES.get(country_code.upper(), COUNTRIES["OTHER"])

def get_language(lang_code: str) -> dict:
    """Retorna los datos del idioma o fallback en."""
    return LANGUAGES.get(lang_code, LANGUAGES["en"])
