"""LuckyGuy. Each row corresponds to one actual Telegram export."""
from pathlib import Path
import json
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "assets" / "lucky"
REGIONS = json.loads((ROOT / "data/lucky_countries.json").read_text(encoding="utf8"))
# locale | export | language | welcome | private setup | free | unavailable
ROWS = """es|Español|Español|Te damos la bienvenida|Unirme al bot|Seguir gratis|Sin operadores verificados
en|English|English|Welcome|Join the bot|Continue for free|No verified operators
pt|Portuguese 1|Português · Portugal|Boas-vindas|Aderir ao bot|Continuar grátis|Sem operadores verificados
pt-BR|Brasilian|Português · Brasil|Boas-vindas|Entrar no bot|Continuar grátis|Sem operadores verificados
ar|Arabic|العربية|مرحباً بك|الانضمام للبوت|المتابعة مجاناً|لا توجد جهات موثقة
cs|Checo|Čeština|Vítejte|Připojit se k botovi|Pokračovat zdarma|Žádní ověření provozovatelé
zh|Chinese|中文|欢迎|加入机器人|免费继续|暂无已核实的运营商
da|Danes|Dansk|Velkommen|Tilmeld mig botten|Fortsæt gratis|Ingen verificerede udbydere
sk|Eslovaco|Slovenčina|Vitajte|Pridať sa k botovi|Pokračovať zdarma|Žiadni overení prevádzkovatelia
fil|Filipino|Filipino|Maligayang pagdating|Sumali sa bot|Magpatuloy nang libre|Walang beripikadong operator
fr|French|Français|Bienvenue|Rejoindre le bot|Continuer gratuitement|Aucun opérateur vérifié
de|German|Deutsch|Willkommen|Bot beitreten|Kostenlos weiter|Keine geprüften Anbieter
el|Griego|Ελληνικά|Καλώς ήρθατε|Σύνδεση με το bot|Συνέχεια δωρεάν|Χωρίς επαληθευμένους παρόχους
hi|Hindi|हिन्दी|स्वागत है|बॉट से जुड़ें|मुफ़्त जारी रखें|कोई सत्यापित ऑपरेटर नहीं
it|Italian|Italiano|Benvenuto|Unisciti al bot|Continua gratis|Nessun operatore verificato
ja|Japanese|日本語|ようこそ|ボットに参加|無料で続ける|確認済みの事業者なし
ko|Korean|한국어|환영합니다|봇 참여|무료로 계속하기|확인된 사업자 없음
nl|Neerlandes|Nederlands|Welkom|Aanmelden bij de bot|Gratis doorgaan|Geen geverifieerde aanbieders
pl|Polaco|Polski|Witamy|Dołącz do bota|Kontynuuj bezpłatnie|Brak zweryfikowanych operatorów
ro|Rumano|Română|Bun venit|Alătură-te botului|Continuă gratuit|Niciun operator verificat
ru|Russian|Русский|Добро пожаловать|Подключить бота|Продолжить бесплатно|Нет проверенных операторов
sv|Swedish|Svenska|Välkommen|Anslut till botten|Fortsätt gratis|Inga verifierade aktörer
tr|Turskish|Türkçe|Hoş geldiniz|Bota katıl|Ücretsiz devam et|Doğrulanmış işletme yok"""
VIDEOS = {key: values for key, *values in (row.split("|") for row in ROWS.splitlines())}

# Initial destinations agreed for the existing video library. One suggested
# locale per destination, without locking the viewer to that language.
DESTINATIONS = {
    "es":"PE CO ES MX AR CL EC UY BO PY VE CR PA GT HN SV NI DO CU GQ PR",
    "en":"GB US CA AU IE NZ", "pt":"PT", "pt-BR":"BR", "ar":"AE",
    "cs":"CZ", "zh":"TW HK", "da":"DK", "sk":"SK", "fil":"PH", "fr":"FR",
    "de":"DE", "el":"GR", "hi":"IN", "it":"IT", "ja":"JP", "ko":"KR",
    "nl":"NL", "pl":"PL", "ro":"RO", "ru":"RU", "sv":"SE", "tr":"TR",
}
PREFERRED = {code:lang for lang, codes in DESTINATIONS.items() for code in codes.split()}
REGIONS = {code:REGIONS[code] for code in PREFERRED}
for code, name in {"PE":"Perú","ES":"España","MX":"México","PA":"Panamá",
                   "DO":"Rep. Dominicana","BR":"Brasil","GQ":"Guinea Ecuatorial",
                   "DE":"Deutschland","IT":"Italia","PL":"Polska","SK":"Slovensko",
                   "CZ":"Česko","RO":"România","NL":"Nederland","GR":"Ελλάδα",
                   "DK":"Danmark","SE":"Sverige","KR":"대한민국","JP":"日本",
                   "RU":"Россия","TW":"台灣","AE":"الإمارات","IN":"भारत"}.items():
    REGIONS[code][0] = name

def video_path(key):
    return MEDIA / (VIDEOS[key][0] + ".mp4")

def flag(code):
    return "".join(chr(127397 + ord(c)) for c in code)

# Public regulator directories only. Examples link to evidence, never affiliate links.
# No country-wide fallback for jurisdictions with local licensing.
SOURCES = {
    "PE": ("MINCETUR · Plataformas tecnológicas", "apuestasdeportivas.mincetur.gob.pe/"),
    "CO": ("Coljuegos · BetPlay / Wplay", "www.coljuegos.gov.co/publicaciones/306375/juegos-operados-por-internet-autorizados/index.php"),
    "ES": ("DGOJ · bet365.es", "ordenacionjuego.es/operadores-juego/operadores-licencia/operadores/hillside-new-media-malta-plc"),
    "PT": ("SRIJ · Betano / Betclic", "www.srij.turismodeportugal.pt/pt/jogos-e-apostas-online/entidades-licenciadas"),
    "FR": ("ANJ · Betclic / Winamax", "www.anj.fr/offre-de-jeu-et-marche/operateurs-agrees"),
    "PL": ("Ministerstwo Finansów · STS / Fortuna", "www.gov.pl/web/finanse/legalny-hazard"),
    "DE": ("GGL · Sportwetten", "gluecksspiel-behoerde.de/de/fuer-spielende/uebersicht-erlaubter-anbieter-whitelist/"),
    "DK": ("Spillemyndigheden · Væddemål", "spillemyndigheden.dk/spiludbydere-med-tilladelse"),
    "SE": ("Spelinspektionen · Vadhållning","www.spelinspektionen.se/licens-o-tillstand/licensregister/"),
    "NL": ("Kansspelautoriteit · TOTO Online", "kansspelautoriteit.nl/kansspelwijzer/toto-online-b-v-onderdeel-van-nederlandse-loterij"),
    "CZ": ("Ministerstvo financí · Seznam", "mf.gov.cz/cs/kontrola-a-regulace/hazardni-hry/prehledy-a-statistiky/prehledy-legalnich-provozovatelu-whiteli/2026"),
    "SK": ("ÚRHH · Legálne webové stránky", "www.urhh.sk/licencie-2/legalne-webove-stranky/"),
    "GR": ("ΕΕΕΠ · Website legality check", "www.gamingcommission.gov.gr/en/public-players/website-legality-check/"),
    "PH": ("PAGCOR · Guarantee", "www.pagcor.ph/press-releases/pagcor-guarantee-subsite-launched-to-fight-illegal-online-games.php"),
    "AE": ("GCGRA · Sports wagering", "www.gcgra.gov.ae/en/licensing/our-licensees"),
    "AU": ("ACMA · Register", "www.acma.gov.au/check-if-gambling-operator-legal"),
    "IE": ("Ireland · Remote bookmakers", "data.gov.ie/dataset/register-of-licensed-remote-bookmaking-operations"),
    "MX": ("SEGOB · Centros de apuestas remotas", "juegosysorteos.segob.gob.mx/salas-de-sorteos-de-numeros-y-centros-de-apuestas-remotas"),
    "GB-GB": ("Gambling Commission · Great Britain", "www.gamblingcommission.gov.uk/public-register/businesses/full"),
    "CA-ON": ("iGaming Ontario · Ontario", "igamingontario.ca/en/player/regulated-igaming-market"),
}
SUBREGIONS = {"CA": ("CA-ON","Ontario"), "GB": ("GB-GB","England / Scotland / Wales")}

def directory(region):
    if region not in SOURCES or date.today() > date(2027, 1, 13):
        return []
    name, domain = SOURCES[region]
    return [{"name": name, "url": "https://" + domain}]

