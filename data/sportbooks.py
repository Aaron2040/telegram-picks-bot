# data/sportbooks.py
# Catálogo de casas de apuestas organizadas por región/país
# Cada casa tiene: id, nombre, emoji, URL de registro, descripción en 5 idiomas

# ──────────────────────────────────────────────────────────────────────────────
# Catálogo principal por región
# ──────────────────────────────────────────────────────────────────────────────

SPORTBOOKS: dict = {

    # ── Latinoamérica ──────────────────────────────────────────────────────────
    "LATAM": [
        {
            "id": "bet365",
            "name": "Bet365",
            "emoji": "🎰",
            "url": "https://www.bet365.com",
            "desc": {
                "en": "One of the world's largest bookmakers. Excellent live betting, wide market coverage, and competitive odds across all sports.",
                "es": "Una de las casas de apuestas más grandes del mundo. Excelente apuestas en vivo, amplia cobertura de mercados y cuotas competitivas en todos los deportes.",
                "pt": "Uma das maiores casas de apostas do mundo. Excelente apostas ao vivo, ampla cobertura de mercados e odds competitivas.",
                "fr": "L'un des plus grands bookmakers mondiaux. Excellent paris en direct, large couverture des marchés et cotes compétitives.",
                "de": "Einer der größten Buchmacher der Welt. Hervorragendes Live-Wetten, breite Marktabdeckung und wettbewerbsfähige Quoten.",
            },
        },
        {
            "id": "betano",
            "name": "Betano",
            "emoji": "🎯",
            "url": "https://www.betano.com",
            "desc": {
                "en": "Fast-growing bookmaker with great promotions, clean interface, and excellent coverage of South American leagues.",
                "es": "Casa de apuestas en rápido crecimiento con excelentes promociones, interfaz limpia y cobertura de ligas sudamericanas.",
                "pt": "Casa de apostas em rápido crescimento com ótimas promoções e cobertura das ligas sul-americanas.",
                "fr": "Bookmaker en pleine expansion, excellentes promotions et bonne couverture des ligues sud-américaines.",
                "de": "Schnell wachsender Buchmacher mit tollen Promotionen und guter Abdeckung südamerikanischer Ligen.",
            },
        },
        {
            "id": "codere",
            "name": "Codere",
            "emoji": "🏆",
            "url": "https://www.codere.mx",
            "desc": {
                "en": "Leading Spanish bookmaker strongly established in Latin America, with casino, sports betting, and excellent bonuses.",
                "es": "Líder español con fuerte presencia en LATAM. Apuestas deportivas, casino y excelentes bonos de bienvenida.",
                "pt": "Líder espanhol com forte presença na América Latina. Apostas esportivas, cassino e excelentes bônus.",
                "fr": "Leader espagnol bien établi en Amérique Latine. Paris sportifs, casino et excellents bonus.",
                "de": "Führender spanischer Buchmacher, stark in Lateinamerika. Sportwetten, Casino und ausgezeichnete Boni.",
            },
        },
        {
            "id": "rivalo",
            "name": "Rivalo",
            "emoji": "⚡",
            "url": "https://www.rivalo.com",
            "desc": {
                "en": "Specialized in Latin American markets with great local support, fast payouts, and tailored promotions for the region.",
                "es": "Especializado en mercados latinoamericanos con soporte local, pagos rápidos y promociones a medida de la región.",
                "pt": "Especializado em mercados latino-americanos com suporte local e pagamentos rápidos.",
                "fr": "Spécialisé dans les marchés latino-américains avec support local et paiements rapides.",
                "de": "Spezialisiert auf lateinamerikanische Märkte mit lokalem Support und schnellen Auszahlungen.",
            },
        },
        {
            "id": "betsson",
            "name": "Betsson",
            "emoji": "🌟",
            "url": "https://www.betsson.com",
            "desc": {
                "en": "Swedish bookmaker with strong reputation and growing presence in LATAM. Solid odds and reliable customer support.",
                "es": "Casa sueca de gran reputación con creciente presencia en LATAM. Cuotas sólidas y soporte confiable.",
                "pt": "Casa sueca com forte reputação e crescente presença na América Latina. Odds sólidas e suporte confiável.",
                "fr": "Bookmaker suédois de grande réputation, présence croissante en LATAM. Cotes solides et support fiable.",
                "de": "Schwedischer Buchmacher mit starkem Ruf und wachsender Präsenz in LATAM.",
            },
        },
        {
            "id": "1xbet",
            "name": "1xBet",
            "emoji": "🔥",
            "url": "https://1xbet.com",
            "desc": {
                "en": "Massive selection of markets with extremely high odds. Hundreds of sports and events available globally.",
                "es": "Enorme selección de mercados con cuotas muy altas. Cientos de deportes y eventos disponibles a nivel mundial.",
                "pt": "Enorme seleção de mercados com odds muito altas. Centenas de esportes disponíveis globalmente.",
                "fr": "Immense sélection de marchés avec des cotes très élevées. Centaines de sports disponibles.",
                "de": "Riesige Auswahl an Märkten mit sehr hohen Quoten. Hunderte von Sportarten weltweit verfügbar.",
            },
        },
    ],

    # ── España ─────────────────────────────────────────────────────────────────
    "ES": [
        {
            "id": "bet365_es",
            "name": "Bet365",
            "emoji": "🎰",
            "url": "https://www.bet365.com",
            "desc": {
                "en": "World leader in online betting. Excellent live streaming, outstanding odds, and one of the best apps available.",
                "es": "Líder mundial en apuestas online. Excelente streaming en vivo, cuotas destacadas y una de las mejores apps disponibles.",
                "pt": "Líder mundial em apostas online. Excelente streaming ao vivo e uma das melhores apps.",
                "fr": "Leader mondial des paris en ligne. Excellent streaming en direct et l'une des meilleures applications.",
                "de": "Weltmarktführer bei Online-Wetten. Exzellentes Live-Streaming und eine der besten Apps.",
            },
        },
        {
            "id": "codere_es",
            "name": "Codere",
            "emoji": "🏆",
            "url": "https://www.codere.es",
            "desc": {
                "en": "Spain's most recognized bookmaker with physical and online presence. Excellent bonuses for new customers.",
                "es": "La casa de apuestas más reconocida en España con presencia física y online. Excelentes bonos para nuevos clientes.",
                "pt": "A casa de apostas mais reconhecida na Espanha. Excelentes bônus para novos clientes.",
                "fr": "La maison de paris la plus reconnue en Espagne. Excellents bonus pour les nouveaux clients.",
                "de": "Spaniens bekanntester Buchmacher mit physischer und Online-Präsenz.",
            },
        },
        {
            "id": "betfair_es",
            "name": "Betfair",
            "emoji": "📈",
            "url": "https://www.betfair.es",
            "desc": {
                "en": "World's largest betting exchange. Bet against other players with the best odds on the market.",
                "es": "La bolsa de apuestas más grande del mundo. Apuesta contra otros jugadores con las mejores cuotas del mercado.",
                "pt": "A maior bolsa de apostas do mundo. Aposte contra outros jogadores com as melhores odds.",
                "fr": "La plus grande bourse de paris au monde. Pariez contre d'autres joueurs avec les meilleures cotes.",
                "de": "Die weltweit größte Wettbörse. Wetten gegen andere Spieler mit besten Quoten.",
            },
        },
        {
            "id": "bwin_es",
            "name": "Bwin",
            "emoji": "⚽",
            "url": "https://www.bwin.es",
            "desc": {
                "en": "Classic European bookmaker with strong football coverage, great live section, and reliable app.",
                "es": "Clásica casa europea con fuerte cobertura de fútbol, excelente sección en vivo y app confiable.",
                "pt": "Casa europeia clássica com forte cobertura de futebol e excelente seção ao vivo.",
                "fr": "Bookmaker européen classique avec forte couverture football et excellente section live.",
                "de": "Klassischer europäischer Buchmacher mit starker Fußballabdeckung.",
            },
        },
        {
            "id": "william_hill_es",
            "name": "William Hill",
            "emoji": "🎩",
            "url": "https://www.williamhill.es",
            "desc": {
                "en": "One of the oldest and most prestigious bookmakers. Legendary odds and excellent customer service.",
                "es": "Una de las casas más antiguas y prestigiosas. Cuotas legendarias y excelente servicio al cliente.",
                "pt": "Uma das casas de apostas mais antigas e prestigiadas. Odds lendárias e excelente atendimento.",
                "fr": "L'un des bookmakers les plus anciens et prestigieux. Cotes légendaires et excellent service.",
                "de": "Einer der ältesten und renommiertesten Buchmacher. Legendäre Quoten.",
            },
        },
    ],

    # ── Brasil ─────────────────────────────────────────────────────────────────
    "BR": [
        {
            "id": "bet365_br",
            "name": "Bet365",
            "emoji": "🎰",
            "url": "https://www.bet365.com",
            "desc": {
                "en": "Global leader available in Brazil. Excellent odds on Brazilian Série A and other local competitions.",
                "es": "Líder global disponible en Brasil. Excelentes cuotas en la Serie A brasileña.",
                "pt": "Líder global disponível no Brasil. Excelentes odds para o Brasileirão Série A e outras competições.",
                "fr": "Leader mondial disponible au Brésil. Excellentes cotes pour le championnat brésilien.",
                "de": "Globaler Marktführer, in Brasilien verfügbar.",
            },
        },
        {
            "id": "betano_br",
            "name": "Betano",
            "emoji": "🎯",
            "url": "https://www.betano.com.br",
            "desc": {
                "en": "Brazil's fastest-growing bookmaker. Pix payments, great odds, and strong Brazilian football coverage.",
                "es": "La casa de apuestas en más rápido crecimiento en Brasil. Pagos vía Pix y excelente cobertura del fútbol brasileño.",
                "pt": "A casa de apostas em maior crescimento no Brasil. Pagamentos via Pix e ótima cobertura do futebol nacional.",
                "fr": "La maison de paris en plus forte croissance au Brésil. Paiements Pix.",
                "de": "Brasiliens am schnellsten wachsender Buchmacher. Pix-Zahlungen.",
            },
        },
        {
            "id": "sportingbet_br",
            "name": "Sportingbet",
            "emoji": "🏅",
            "url": "https://www.sportingbet.com.br",
            "desc": {
                "en": "One of the oldest bookmakers in Brazil with strong local presence and competitive odds.",
                "es": "Una de las casas más antiguas en Brasil con sólida presencia local.",
                "pt": "Uma das casas de apostas mais antigas no Brasil com forte presença local e odds competitivas.",
                "fr": "L'un des plus anciens bookmakers au Brésil.",
                "de": "Einer der ältesten Buchmacher Brasiliens.",
            },
        },
        {
            "id": "pixbet_br",
            "name": "Pixbet",
            "emoji": "💫",
            "url": "https://www.pixbet.com",
            "desc": {
                "en": "Brazilian digital-first bookmaker with instant Pix withdrawals in seconds and great bonuses.",
                "es": "Casa brasileña nativa digital, con retiros vía Pix en segundos y excelentes bonos.",
                "pt": "Casa de apostas brasileira nativa digital, com saques instantâneos via Pix em segundos.",
                "fr": "Bookmaker brésilien 100% digital, retraits instantanés via Pix.",
                "de": "Brasilianischer Digital-Buchmacher mit sofortigen Pix-Auszahlungen.",
            },
        },
    ],

    # ── Estados Unidos / Canadá ────────────────────────────────────────────────
    "US": [
        {
            "id": "draftkings",
            "name": "DraftKings",
            "emoji": "🦅",
            "url": "https://www.draftkings.com",
            "desc": {
                "en": "America's top sportsbook. Daily fantasy sports leader evolved into a full sportsbook with great promotions.",
                "es": "La casa de apuestas líder en EE.UU. Nació como líder en fantasy sports con excelentes promociones.",
                "pt": "Principal sportsbook dos EUA. Líder em fantasy sports evoluído para uma sportsbook completa.",
                "fr": "Le principal sportsbook américain. Leader des fantasy sports reconverti en bookmaker complet.",
                "de": "Amerikas führendes Sportsbook. Mit ausgezeichneten Promotionen.",
            },
        },
        {
            "id": "fanduel",
            "name": "FanDuel",
            "emoji": "🏈",
            "url": "https://www.fanduel.com",
            "desc": {
                "en": "One of the US's most popular sportsbooks. Excellent NFL, NBA, and MLB coverage with easy-to-use interface.",
                "es": "Uno de los sportsbooks más populares en EE.UU. Excelente cobertura de NFL, NBA y MLB.",
                "pt": "Um dos sportsbooks mais populares dos EUA. Excelente cobertura de NFL, NBA e MLB.",
                "fr": "L'un des sportsbooks les plus populaires aux États-Unis.",
                "de": "Eines der beliebtesten Sportsbooks in den USA.",
            },
        },
        {
            "id": "betmgm",
            "name": "BetMGM",
            "emoji": "♠️",
            "url": "https://www.betmgm.com",
            "desc": {
                "en": "MGM's premium sportsbook. Luxurious experience with great odds and exclusive VIP promotions.",
                "es": "El sportsbook premium de MGM. Experiencia de lujo con excelentes cuotas y promociones VIP.",
                "pt": "O sportsbook premium da MGM. Experiência de luxo com ótimas odds e promoções VIP.",
                "fr": "Le sportsbook premium de MGM. Expérience de luxe et promotions VIP.",
                "de": "MGMs Premium-Sportsbook. Luxuriöses Erlebnis mit VIP-Promotionen.",
            },
        },
        {
            "id": "caesars",
            "name": "Caesars Sportsbook",
            "emoji": "🏛️",
            "url": "https://www.caesars.com/sportsbook-and-casino",
            "desc": {
                "en": "Backed by the legendary Caesars brand. Massive loyalty rewards and top odds in the US market.",
                "es": "Respaldado por la legendaria marca Caesars. Grandes recompensas de lealtad y cuotas top del mercado.",
                "pt": "Respaldado pela lendária marca Caesars. Grandes recompensas de fidelidade e ótimas odds.",
                "fr": "Soutenu par la légendaire marque Caesars. Grandes récompenses de fidélité.",
                "de": "Unterstützt von der legendären Caesars-Marke. Starke Treueprämien.",
            },
        },
    ],

    # ── Europa (UK, FR, DE, IT y otros) ──────────────────────────────────────
    "EU": [
        {
            "id": "bet365_eu",
            "name": "Bet365",
            "emoji": "🎰",
            "url": "https://www.bet365.com",
            "desc": {
                "en": "The world's #1 bookmaker. Unparalleled live streaming, comprehensive markets, and top-notch mobile app.",
                "es": "El bookmaker #1 del mundo. Streaming en vivo sin igual y app móvil de primera.",
                "pt": "O bookmaker nº 1 do mundo. Streaming ao vivo incomparável e app móvel de primeira linha.",
                "fr": "Le bookmaker n°1 mondial. Streaming live inégalé et application mobile de pointe.",
                "de": "Der weltweite #1-Buchmacher. Unübertroffenes Live-Streaming.",
            },
        },
        {
            "id": "william_hill_eu",
            "name": "William Hill",
            "emoji": "🎩",
            "url": "https://www.williamhill.com",
            "desc": {
                "en": "Over 80 years of history. One of the most trusted names in sports betting with great odds.",
                "es": "Más de 80 años de historia. Uno de los nombres más confiables en apuestas deportivas.",
                "pt": "Mais de 80 anos de história. Um dos nomes mais confiáveis nas apostas esportivas.",
                "fr": "Plus de 80 ans d'histoire. L'un des noms les plus fiables dans les paris sportifs.",
                "de": "Über 80 Jahre Geschichte. Einer der vertrauenswürdigsten Buchmacher.",
            },
        },
        {
            "id": "betfair_eu",
            "name": "Betfair",
            "emoji": "📈",
            "url": "https://www.betfair.com",
            "desc": {
                "en": "The world's largest betting exchange. Bet against other players for better odds than traditional bookmakers.",
                "es": "La bolsa de apuestas más grande del mundo. Apuesta contra otros jugadores para mejores cuotas.",
                "pt": "A maior bolsa de apostas do mundo. Aposte contra outros jogadores para odds melhores.",
                "fr": "La plus grande bourse de paris au monde.",
                "de": "Die weltweit größte Wettbörse.",
            },
        },
        {
            "id": "paddy_power",
            "name": "Paddy Power",
            "emoji": "🍀",
            "url": "https://www.paddypower.com",
            "desc": {
                "en": "Ireland's most popular bookmaker, famous for humor and great promotions. Excellent football and racing odds.",
                "es": "El bookmaker más popular de Irlanda, famoso por excelentes promociones.",
                "pt": "O bookmaker mais popular da Irlanda. Famoso por promoções excelentes.",
                "fr": "Le bookmaker le plus populaire d'Irlande, célèbre pour ses promotions.",
                "de": "Irlands beliebtester Buchmacher mit tollen Promotionen.",
            },
        },
        {
            "id": "unibet",
            "name": "Unibet",
            "emoji": "🔵",
            "url": "https://www.unibet.com",
            "desc": {
                "en": "Part of the Kindred Group. Great variety of sports, competitive odds, and excellent live betting.",
                "es": "Parte del Grupo Kindred. Gran variedad de deportes, cuotas competitivas y excelentes apuestas en vivo.",
                "pt": "Parte do Grupo Kindred. Grande variedade de esportes e odds competitivas.",
                "fr": "Partie du Groupe Kindred. Grande variété de sports.",
                "de": "Teil der Kindred Group. Große Sportvielfalt.",
            },
        },
    ],

    # ── Resto del Mundo ────────────────────────────────────────────────────────
    "OTHER": [
        {
            "id": "bet365_other",
            "name": "Bet365",
            "emoji": "🎰",
            "url": "https://www.bet365.com",
            "desc": {
                "en": "Available in most countries. The world's most popular bookmaker with the widest market coverage.",
                "es": "Disponible en la mayoría de países. El bookmaker más popular del mundo.",
                "pt": "Disponível na maioria dos países. O bookmaker mais popular do mundo.",
                "fr": "Disponible dans la plupart des pays. Le bookmaker le plus populaire au monde.",
                "de": "In den meisten Ländern verfügbar. Der weltweit beliebteste Buchmacher.",
            },
        },
        {
            "id": "1xbet_other",
            "name": "1xBet",
            "emoji": "🔥",
            "url": "https://1xbet.com",
            "desc": {
                "en": "Globally available with thousands of markets and events. Very high odds and generous welcome bonus.",
                "es": "Disponible globalmente con miles de mercados. Cuotas muy altas y bono de bienvenida generoso.",
                "pt": "Disponível globalmente com milhares de mercados. Odds muito altas e bônus generoso.",
                "fr": "Disponible mondialement avec des milliers de marchés.",
                "de": "Weltweit verfügbar mit tausenden Märkten.",
            },
        },
        {
            "id": "betano_other",
            "name": "Betano",
            "emoji": "🎯",
            "url": "https://www.betano.com",
            "desc": {
                "en": "Fast-growing global bookmaker with excellent promotions and user-friendly interface.",
                "es": "Casa de apuestas global en rápido crecimiento con excelentes promociones.",
                "pt": "Casa de apostas global em crescimento com excelentes promoções.",
                "fr": "Bookmaker mondial en forte croissance.",
                "de": "Schnell wachsender globaler Buchmacher.",
            },
        },
        {
            "id": "bwin_other",
            "name": "Bwin",
            "emoji": "⚽",
            "url": "https://www.bwin.com",
            "desc": {
                "en": "Classic European bookmaker available worldwide. Great football coverage and live betting section.",
                "es": "Clásica casa europea disponible a nivel mundial. Gran cobertura de fútbol.",
                "pt": "Casa europeia clássica disponível mundialmente.",
                "fr": "Bookmaker européen classique disponible dans le monde entier.",
                "de": "Klassischer europäischer Buchmacher weltweit verfügbar.",
            },
        },
    ],
}


# ──────────────────────────────────────────────────────────────────────────────
# Mapa de País → Región de Sportbooks
# ──────────────────────────────────────────────────────────────────────────────

COUNTRY_TO_REGION: dict = {
    # Latinoamérica
    "MX": "LATAM", "CO": "LATAM", "AR": "LATAM",
    "PE": "LATAM", "CL": "LATAM", "EC": "LATAM",
    # España
    "ES": "ES",
    # Brasil
    "BR": "BR",
    # Estados Unidos / Canadá
    "US": "US", "CA": "US",
    # Europa
    "GB": "EU", "FR": "EU", "DE": "EU", "IT": "EU",
    # Resto
    "AU": "OTHER", "OTHER": "OTHER",
}

# Nombres de región legibles por idioma
REGION_NAMES: dict = {
    "LATAM": {
        "en": "🌎 Latin America",
        "es": "🌎 Latinoamérica",
        "pt": "🌎 América Latina",
        "fr": "🌎 Amérique Latine",
        "de": "🌎 Lateinamerika",
    },
    "ES": {
        "en": "🇪🇸 Spain",
        "es": "🇪🇸 España",
        "pt": "🇪🇸 Espanha",
        "fr": "🇪🇸 Espagne",
        "de": "🇪🇸 Spanien",
    },
    "BR": {
        "en": "🇧🇷 Brazil",
        "es": "🇧🇷 Brasil",
        "pt": "🇧🇷 Brasil",
        "fr": "🇧🇷 Brésil",
        "de": "🇧🇷 Brasilien",
    },
    "US": {
        "en": "🇺🇸 United States / Canada",
        "es": "🇺🇸 Estados Unidos / Canadá",
        "pt": "🇺🇸 Estados Unidos / Canadá",
        "fr": "🇺🇸 États-Unis / Canada",
        "de": "🇺🇸 USA / Kanada",
    },
    "EU": {
        "en": "🇪🇺 Europe (UK, FR, DE, IT...)",
        "es": "🇪🇺 Europa (UK, FR, DE, IT...)",
        "pt": "🇪🇺 Europa (UK, FR, DE, IT...)",
        "fr": "🇪🇺 Europe (UK, FR, DE, IT...)",
        "de": "🇪🇺 Europa (UK, FR, DE, IT...)",
    },
    "OTHER": {
        "en": "🌍 Rest of the World",
        "es": "🌍 Resto del Mundo",
        "pt": "🌍 Resto do Mundo",
        "fr": "🌍 Reste du Monde",
        "de": "🌍 Rest der Welt",
    },
}


def get_region_for_country(country_code: str) -> str:
    """Retorna la región de sportbooks para un código de país dado."""
    return COUNTRY_TO_REGION.get(country_code, "OTHER")


def get_region_name(region: str, lang: str = "en") -> str:
    """Retorna el nombre legible de una región en el idioma indicado."""
    region_data = REGION_NAMES.get(region, REGION_NAMES["OTHER"])
    return region_data.get(lang) or region_data.get("en", region)
