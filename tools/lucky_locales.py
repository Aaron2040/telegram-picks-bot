from pathlib import Path
import sys,json
from babel import Locale
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from utils.lucky import VIDEOS, REGIONS
names = {}
for key in VIDEOS:
    loc = Locale.parse(key,sep="-")
    names[key] = {country:loc.territories[country] for country in REGIONS}
(root/'data/lucky_names.json').write_text(json.dumps(names,ensure_ascii=False,indent=1),encoding='utf8')
