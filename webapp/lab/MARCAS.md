# Marcas del selector de ligas

Revisión del 21 de diciembre de 2026 para la temporada 2026/27. Las claves de partidos se conservan aunque cambie el nombre comercial. El país, el título que se muestra al usuario y el nombre de archivo están en `badges` de `app.js`. El servidor publica únicamente los diez recursos habilitados en `tools/admin_lab.py`. Los nombres nuevos evitan reutilizar la copia anterior de la caché.

| Liga | Referencia | Recurso mostrado |
| --- | --- | --- |
| [Premier League](https://www.premierleague.com/) | [Símbolo oficial](https://www.premierleague.com/resources/v1.60.4/i/svg-output/icons.svg) `elements-pl-logo-dark` | ENG-26.svg |
| [LALIGA EA SPORTS](https://www.laliga.com/laliga-easports) | [Símbolo de las dos eles y color coral](https://www.laliga.com/noticias/laliga-inaugura-una-nueva-era-presenta-nuevo-posicionamiento-estrategico-y-marca-a-nivel-internacional), versión monocroma | ESP.png |
| [Serie A Enilive](https://en.legaseriea.it/serie-a) | [Insignia de la navegación oficial](https://images.legaseriea.it/image/private/t_q_good/v1766422496/prd/assets/icons/nav-serieaeni-v2_qoj76t.png) | ITA-26.png |
| [Bundesliga](https://www.bundesliga.com/en/bundesliga) | [Versión horizontal para fondo oscuro](https://www.bundesliga.com/assets/logo/bundesliga_neg.svg) | GER-26.svg |
| [Ligue 1 McDonald’s](https://ligue1.com/) | [Logotipo de cabecera](https://ligue1.com/images/Logo_Ligue1.webp) | FRA.webp |
| [VriendenLoterij Eredivisie](https://eredivisie.nl/) | [Símbolo oficial](https://eredivisie.nl/build/svg-sprite/sprite.svg?v=b3fed0a7) `logo-vl-eredivisie-full` | NED-26.svg |
| [Liga Portugal Betclic](https://www.ligaportugal.pt/) | [Versión vertical blanca](https://www.ligaportugal.pt/backoffice/assets/LP_Betclic_VERT_WHITE_aced55df61.png) | POR-26.png |
| [Jupiler Pro League](https://www.proleague.be/jpl) | [Escudo blanco de la nueva identidad](https://statics-maker.llt-services.com/prl/images/2026/07/29/original/55bcad51-ee4e-4364-be02-6ed4db2d6a08-786.png) | BEL-26.png |
| [Trendyol Süper Lig](https://www.tff.org/default.aspx?pageID=1314) | [Insignia de la retransmisora beIN Sports](https://media02.tr.beinsports.com/img/org/1/O18.png) en blanco mediante CSS. El servidor de la federación no respondió a la descarga directa. | TUR-26.png |
| [3F Superliga](https://superliga.dk/) | [Emblema y verde de la liga](https://superliga.dk/nyheder/3f-superliga-far-nyt-look-til-den-nye-saeson) | DEN.webp |

Los fondos se eligieron para dar contraste a cada marca. Para revisar un cambio de patrocinio, comprobar el encabezado de la competición, el buscador por nombre antiguo y nuevo, la navegación por teclado y el aspecto al mantener pulsada una tarjeta.

## Banderas

Los PNG proceden de [Flagpedia](https://flagpedia.net/download/api), en el formato `https://flagcdn.com/w320/{código}.png`. El módulo local `flags.js` agrupa las diez imágenes en una sola descarga. Inglaterra emplea `gb-eng`. Los índices de territorio proceden de Natural Earth y se preparan con `tools/build_league_atlas.py`. La proyección y el encuadre de cada bandera se ajustan en `globe.js` sin enviar ubicación ni datos del usuario a terceros.
