"""Group display names by country while preserving site-specific coverage."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from tools.mini_welcome import (VIDEOS,REGIONS,TEXT,TRIAL,TRY,COMMUNITY)

ROOT=Path(__file__).resolve().parents[1]
AREAS=json.loads((ROOT/"data/areas.json").read_text(encoding="utf8"))
# The historical directory keeps unverified / non-equivalent products for audit.
EXCLUDED={"JP","PR"}
def national(catalog):
    result={}
    for key,items in catalog.items():
        country=key.split("-")[0]
        if country in EXCLUDED:
            continue
        grouping=result.setdefault(country,{})
        zones=[name for code,name in AREAS["divisions"].get(country,{}).items()
               if AREAS["sharedCatalog"].get(country+"-"+code,country+"-"+code)==key]
        for site in items:
            link=urlsplit(site["url"])
            if link.scheme!="https" or not link.hostname or link.username or link.password or link.port or link.query or link.fragment:
                continue
            name=site["name"].split(" · ")[0].removesuffix(" Sportsbook")
            brand=grouping.setdefault(name.casefold(),dict(name=name,icon=site.get("icon",""),sites=[]))
            if not brand["icon"]:
                brand["icon"]=site.get("icon","")
            match=next((v for v in brand["sites"] if v["url"]==site["url"]),None)
            if match:
                match["zones"].extend(x for x in zones if x not in match["zones"])
                continue
            label=site["name"].split(" · ",1)[-1] if " · " in site["name"] else ""
            if country=="CH":
                label="JU · NE · VD · VS · GE · FR" if name=="Jouez Sport" else "CH-DE · Ticino"
            if country=="FI":
                label="FI · ❌ Åland"
            if country=="BA":
                label="Federacija BiH"
            if key=="AR-R":
                label="Río Negro · ❌ Localidades andinas"
            brand["sites"].append(dict(url=site["url"],zones=zones[:],label=label,
                checked=site.get("responded",False),source=site.get("evidence","")))
    return {k:list(v.values()) for k,v in result.items() if v}

def language_asset(countries):
    translations={}
    for lang,v in VIDEOS.items():
        translations[lang]=dict(name=v[1],greet=v[2],free=v[4],residence=TEXT[lang][0],
            language=TEXT[lang][1],retry=TEXT[lang][2],start=TRY[lang],join=COMMUNITY[lang][0],
            terms=TRIAL[lang][:5])
    areas={country:list(divisions.values()) for country,divisions in AREAS["divisions"].items()
           if country in countries}
    data=dict(locales=translations,countries=sorted(countries),residences=sorted(REGIONS),areas=areas)
    return ("const directory="+json.dumps(data,ensure_ascii=False)+";").encode()
