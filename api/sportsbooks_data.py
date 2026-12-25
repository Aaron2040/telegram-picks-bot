# api/sportsbooks_data.py
# Casas de apuestas recomendadas por país/región para la Mini App

SPORTSBOOKS: dict[str, list[dict]] = {

    # ── Perú ───────────────────────────────────────────────────────────────
    "PE": [
        {"name": "Bet365",   "url": "https://www.bet365.com",   "bonus": "Bono de bienvenida",    "logo": "🎯"},
        {"name": "1xBet",    "url": "https://1xbet.com/es",     "bonus": "100% hasta S/500",      "logo": "🏆"},
        {"name": "Betsson",  "url": "https://www.betsson.pe",   "bonus": "100% hasta S/200",      "logo": "⭐"},
        {"name": "Codere",   "url": "https://www.codere.pe",    "bonus": "50% hasta S/300",       "logo": "🔥"},
        {"name": "Betsafe",  "url": "https://www.betsafe.com",  "bonus": "Bono en tu 1er depósito","logo": "💎"},
    ],

    # ── México ─────────────────────────────────────────────────────────────
    "MX": [
        {"name": "Betsson",   "url": "https://www.betsson.mx",   "bonus": "100% hasta $3,000 MXN", "logo": "⭐"},
        {"name": "Caliente",  "url": "https://www.caliente.mx",  "bonus": "Apuesta gratis",        "logo": "🌶️"},
        {"name": "Codere",    "url": "https://www.codere.mx",    "bonus": "50% hasta $1,500 MXN",  "logo": "🔥"},
        {"name": "1xBet",     "url": "https://1xbet.com/es",     "bonus": "100% hasta $5,000 MXN", "logo": "🏆"},
        {"name": "Bet365",    "url": "https://www.bet365.com",   "bonus": "Bono de bienvenida",    "logo": "🎯"},
        {"name": "Sportium",  "url": "https://www.sportium.mx",  "bonus": "Hasta $2,000 MXN",      "logo": "💙"},
    ],

    # ── Colombia ───────────────────────────────────────────────────────────
    "CO": [
        {"name": "Bet365",   "url": "https://www.bet365.com",   "bonus": "Bono de bienvenida",    "logo": "🎯"},
        {"name": "Betplay",  "url": "https://www.betplay.com.co","bonus": "Plataforma local #1",   "logo": "🇨🇴"},
        {"name": "1xBet",    "url": "https://1xbet.com/es",     "bonus": "100% hasta $500k COP",  "logo": "🏆"},
        {"name": "Codere",   "url": "https://www.codere.co",    "bonus": "50% bono",              "logo": "🔥"},
        {"name": "Betsson",  "url": "https://www.betsson.co",   "bonus": "100% hasta $200k COP",  "logo": "⭐"},
        {"name": "Rushbet",  "url": "https://rushbet.co",       "bonus": "Hasta $400k COP",       "logo": "⚡"},
    ],

    # ── Argentina ──────────────────────────────────────────────────────────
    "AR": [
        {"name": "Betsson",    "url": "https://www.betsson.ar",  "bonus": "100% hasta $5,000 ARS", "logo": "⭐"},
        {"name": "Codere",     "url": "https://www.codere.ar",   "bonus": "50% bono bienvenida",   "logo": "🔥"},
        {"name": "William Hill","url": "https://sports.williamhill.com","bonus": "Apuesta sin riesgo","logo": "👑"},
        {"name": "1xBet",      "url": "https://1xbet.com/es",   "bonus": "100% hasta $10k ARS",   "logo": "🏆"},
        {"name": "Betsafe",    "url": "https://www.betsafe.com", "bonus": "Bono primer depósito",  "logo": "💎"},
    ],

    # ── Chile ──────────────────────────────────────────────────────────────
    "CL": [
        {"name": "Bet365",   "url": "https://www.bet365.com",   "bonus": "Bono de bienvenida",    "logo": "🎯"},
        {"name": "Betsson",  "url": "https://www.betsson.cl",   "bonus": "100% hasta $50k CLP",   "logo": "⭐"},
        {"name": "1xBet",    "url": "https://1xbet.com/es",     "bonus": "100% hasta $100k CLP",  "logo": "🏆"},
        {"name": "Codere",   "url": "https://www.codere.cl",    "bonus": "50% hasta $30k CLP",    "logo": "🔥"},
        {"name": "Betsafe",  "url": "https://www.betsafe.com",  "bonus": "Bono sin límite",       "logo": "💎"},
    ],

    # ── Ecuador / Bolivia / Paraguay / Uruguay / Venezuela / LATAM general ─
    "EC": [
        {"name": "1xBet",   "url": "https://1xbet.com/es",     "bonus": "100% hasta $100",       "logo": "🏆"},
        {"name": "Bet365",  "url": "https://www.bet365.com",   "bonus": "Bono de bienvenida",    "logo": "🎯"},
        {"name": "Betsson", "url": "https://www.betsson.com",  "bonus": "100% hasta $200",       "logo": "⭐"},
        {"name": "Betway",  "url": "https://www.betway.com",   "bonus": "100% hasta $100",       "logo": "🌊"},
    ],

    # ── Brasil ─────────────────────────────────────────────────────────────
    "BR": [
        {"name": "Betano",   "url": "https://br.betano.com",   "bonus": "100% até R$500",        "logo": "🟢"},
        {"name": "Bet365",   "url": "https://www.bet365.com",  "bonus": "Bônus de boas-vindas",  "logo": "🎯"},
        {"name": "Sportingbet","url":"https://www.sportingbet.com.br","bonus":"R$50 grátis",      "logo": "⚽"},
        {"name": "1xBet",    "url": "https://1xbet.com/pt",    "bonus": "100% até R$1.500",      "logo": "🏆"},
        {"name": "Betsson",  "url": "https://www.betsson.com", "bonus": "100% até R$500",        "logo": "⭐"},
        {"name": "KTO",      "url": "https://www.kto.com",     "bonus": "R$200 bônus",           "logo": "💛"},
    ],

    # ── España ─────────────────────────────────────────────────────────────
    "ES": [
        {"name": "Bet365",    "url": "https://www.bet365.es",    "bonus": "Bono de bienvenida",  "logo": "🎯"},
        {"name": "Bwin",      "url": "https://sports.bwin.es",   "bonus": "100% hasta €100",     "logo": "🔵"},
        {"name": "Codere",    "url": "https://www.codere.es",    "bonus": "€10 sin depósito",    "logo": "🔥"},
        {"name": "888sport",  "url": "https://www.888sport.es",  "bonus": "Apuesta gratis €30",  "logo": "🎱"},
        {"name": "Betfair",   "url": "https://www.betfair.es",   "bonus": "€20 apuesta gratis",  "logo": "🏇"},
        {"name": "Sportium",  "url": "https://www.sportium.es",  "bonus": "100% hasta €200",     "logo": "💙"},
    ],

    # ── Reino Unido ────────────────────────────────────────────────────────
    "GB": [
        {"name": "Bet365",    "url": "https://www.bet365.com",   "bonus": "Up to £100 bonus",    "logo": "🎯"},
        {"name": "William Hill","url":"https://sports.williamhill.com","bonus":"£30 free bets",   "logo": "👑"},
        {"name": "Paddy Power","url":"https://www.paddypower.com","bonus":"£40 free bets",        "logo": "🍀"},
        {"name": "Ladbrokes", "url": "https://www.ladbrokes.com","bonus": "£20 free bet",        "logo": "🏴󠁧󠁢󠁥󠁮󠁧󠁿"},
        {"name": "Betfair",   "url": "https://www.betfair.com",  "bonus": "Exchange + £20 free", "logo": "🏇"},
        {"name": "Sky Bet",   "url": "https://m.skybet.com",     "bonus": "£30 free bet",        "logo": "🌤️"},
    ],

    # ── Francia ────────────────────────────────────────────────────────────
    "FR": [
        {"name": "Unibet",    "url": "https://www.unibet.fr",    "bonus": "Mise remboursée €100","logo": "⚡"},
        {"name": "Winamax",   "url": "https://www.winamax.fr",   "bonus": "Bonus €200",          "logo": "🃏"},
        {"name": "PMU",       "url": "https://paris-sportifs.pmu.fr","bonus": "€100 offerts",     "logo": "🐎"},
        {"name": "Betclic",   "url": "https://www.betclic.fr",   "bonus": "Bonus €25",           "logo": "💚"},
        {"name": "Bwin",      "url": "https://sports.bwin.fr",   "bonus": "100% jusqu'à €100",   "logo": "🔵"},
    ],

    # ── Alemania ───────────────────────────────────────────────────────────
    "DE": [
        {"name": "Bet365",    "url": "https://www.bet365.de",    "bonus": "Willkommensbonus",    "logo": "🎯"},
        {"name": "Bwin",      "url": "https://sports.bwin.de",   "bonus": "100% bis €100",       "logo": "🔵"},
        {"name": "Tipico",    "url": "https://www.tipico.de",    "bonus": "€100 Bonus",          "logo": "⚽"},
        {"name": "Interwetten","url":"https://www.interwetten.de","bonus":"€100 Willkommensbonus","logo": "🎰"},
        {"name": "Betano",    "url": "https://de.betano.com",    "bonus": "100% bis €100",       "logo": "🟢"},
    ],

    # ── Australia ──────────────────────────────────────────────────────────
    "AU": [
        {"name": "Sportsbet",  "url": "https://www.sportsbet.com.au","bonus": "$501 first bet",  "logo": "🦘"},
        {"name": "Ladbrokes",  "url": "https://www.ladbrokes.com.au","bonus": "$50 bonus bet",   "logo": "🏴󠁧󠁢󠁥󠁮󠁧󠁿"},
        {"name": "TAB",        "url": "https://www.tab.com.au",      "bonus": "$100 bonus",      "logo": "🐎"},
        {"name": "Bet365",     "url": "https://www.bet365.com.au",   "bonus": "Welcome offer",   "logo": "🎯"},
        {"name": "Neds",       "url": "https://www.neds.com.au",     "bonus": "$250 first bet",  "logo": "💜"},
    ],

    # ── USA ────────────────────────────────────────────────────────────────
    "US": [
        {"name": "DraftKings", "url": "https://www.draftkings.com",  "bonus": "Up to $1,000 bonus","logo": "🏈"},
        {"name": "FanDuel",    "url": "https://www.fanduel.com",     "bonus": "$150 in bonuses",  "logo": "🎯"},
        {"name": "BetMGM",     "url": "https://www.betmgm.com",     "bonus": "$1,500 risk-free",  "logo": "💎"},
        {"name": "Caesars",    "url": "https://www.caesarssportsbook.com","bonus":"$1,250 first bet","logo":"👑"},
        {"name": "PointsBet",  "url": "https://us.pointsbet.com",   "bonus": "2x $500 second chance","logo":"⚡"},
    ],

    # ── Canada ─────────────────────────────────────────────────────────────
    "CA": [
        {"name": "Bet365",     "url": "https://www.bet365.com",     "bonus": "Up to C$200 bonus","logo": "🎯"},
        {"name": "Sports Interaction","url":"https://www.si.com",   "bonus": "C$125 free bet",   "logo": "🍁"},
        {"name": "Betway",     "url": "https://ca.betway.com",      "bonus": "C$200 first deposit","logo":"🌊"},
        {"name": "888sport",   "url": "https://www.888sport.ca",    "bonus": "C$30 free bet",    "logo": "🎱"},
    ],

    # ── Nigeria / Ghana / Kenya / África ───────────────────────────────────
    "NG": [
        {"name": "Bet9ja",    "url": "https://www.bet9ja.com",      "bonus": "200% up to ₦100k", "logo": "🇳🇬"},
        {"name": "1xBet",     "url": "https://1xbet.com",           "bonus": "200% up to ₦145k", "logo": "🏆"},
        {"name": "Betway",    "url": "https://ng.betway.com",       "bonus": "200% bonus",       "logo": "🌊"},
        {"name": "Sportybet", "url": "https://sportybet.com",       "bonus": "200% up to ₦50k",  "logo": "⚡"},
    ],
}

# Países que no tienen casas específicas → usar lista genérica
GENERIC_SPORTSBOOKS = [
    {"name": "Bet365",   "url": "https://www.bet365.com",  "bonus": "Welcome bonus",     "logo": "🎯"},
    {"name": "1xBet",    "url": "https://1xbet.com",       "bonus": "100% first deposit","logo": "🏆"},
    {"name": "Betsson",  "url": "https://www.betsson.com", "bonus": "100% bonus",        "logo": "⭐"},
    {"name": "Betway",   "url": "https://www.betway.com",  "bonus": "100% up to $100",   "logo": "🌊"},
    {"name": "William Hill","url":"https://sports.williamhill.com","bonus":"Free bets",   "logo": "👑"},
]

# Grupos LATAM para países sin lista propia
_LATAM_CODES = {"BO","PY","UY","VE","GT","HN","SV","NI","CR","PA","DO","CU"}
for _code in _LATAM_CODES:
    SPORTSBOOKS[_code] = SPORTSBOOKS["EC"]  # Reutiliza lista genérica LATAM

def get_sportsbooks(country_code: str) -> list[dict]:
    """Retorna la lista de casas de apuestas para el código de país dado."""
    return SPORTSBOOKS.get(country_code.upper(), GENERIC_SPORTSBOOKS)
