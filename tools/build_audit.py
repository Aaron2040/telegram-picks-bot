"""Build a local audit snapshot from regulator results, never from affiliate lists."""
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
cache = ROOT / 'tmp'
es = {}
for code, title, expected in [(72,'Contrapartida',47),(71,'Cruzadas',1),(73,'Mutuas',2)]:
    count = 0
    for page in range((expected+9)//10):
        filename = f"es{code}" + (f"p{page}" if page else "") + ".html"
        raw = (cache/filename).read_text(encoding="utf8")
        assert f'value="{code}" data-parent="70" selected' in raw
        for link,name in re.findall(r'headers="view-title-table-column"[^>]*><a href="([^"]+)"[^>]*>([^<]+)</a>',raw):
            assert link.startswith("/operadores-juego/operadores-licencia/operadores/")
            es.setdefault(html.unescape(name).strip(),[]).append(title)
            count+=1
    assert count==expected
pe = []
for entry in json.loads((cache/"mincetur.json").read_text(encoding="utf8"))["d"]:
    if entry["SERVTECN"]!="APUESTAS DEPORTIVAS" or entry["NUM_EXPEDIENTE"]!="VIGENTE":
        continue
    domain=urlsplit("https://"+entry["WEB"].split("://")[-1]).hostname.removeprefix("www.")
    pe.append([domain,entry["NOMBRE_COMERCIAL"]+" · RD "+entry["DATO1"]])
data={"pe":sorted(pe),"es":[[name," · ".join(types)] for name,types in sorted(es.items())],"mx":[]}
print({k:len(v) for k,v in data.items()})
(ROOT/"webapp/wallet/audit.json").write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding="utf8")
