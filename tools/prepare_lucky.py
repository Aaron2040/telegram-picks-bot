"""Build Telegram copies and country labels locally. Requires Babel and imageio-ffmpeg."""
import json
import subprocess
from pathlib import Path
import imageio_ffmpeg
from babel import Locale
from babel.numbers import get_territory_currencies

root = Path(__file__).resolve().parents[1]
dest = root / 'assets' / 'lucky'
dest.mkdir(parents=True, exist_ok=True)
countries = {}
for code, name in Locale.parse('en').territories.items():
    if len(code) != 2 or code in 'EU EZ UN ZZ XA XB QO AC CP DG EA IC TA'.split():
        continue
    currencies = get_territory_currencies(code)
    countries[code] = [name, currencies[0] if currencies else '']
(root/'data'/'lucky_countries.json').write_text(json.dumps(countries,ensure_ascii=False,indent=1),encoding='utf8')
print('countries', len(countries), flush=True)
for src in sorted((Path.home()/'Downloads'/'VIDEOS_BOT').glob('*.mp4')):
    out = dest / src.name
    if out.exists():
        continue
    args = [imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i',str(src)]
    if src.name == 'Filipino.mp4':
        args += ['-i',str(root/'tmp/visual-bots-traducciones/bienvenida-fil-PH-speecht5.wav'),'-map','0:v:0','-map','1:a:0']
    tmp = out.with_suffix('.part.mp4')
    subprocess.run(args+['-vf',"scale='min(1280,iw)':-2",'-c:v','libx264','-preset','veryfast','-threads','5','-crf','23','-maxrate','2600k','-bufsize','4600k','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-y',str(tmp)],check=True)
    assert 100000 < tmp.stat().st_size < 50000000
    tmp.replace(out)
    print(src.name,out.stat().st_size,flush=True)

# Non-promotional opening for markets pending review.
(dest/'intro').mkdir(exist_ok=True)
for src in dest.glob('*.mp4'):
    out = dest/'intro'/src.name
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i',str(src),
                    '-t','6','-vf','fade=t=out:st=5:d=1','-af','afade=t=out:st=5:d=1',
                    '-c:v','libx264','-preset','ultrafast','-threads','5','-c:a','aac',
                    '-movflags','+faststart','-y',str(out)],check=True)
