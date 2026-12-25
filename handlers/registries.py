"""Private regulator lookup, independent of credits and trial membership."""
from telegram import InlineKeyboardMarkup
from utils.buttons import inline_button
from utils.lucky import directory, flag, VIDEOS
from utils.lucky_text import NAMES
import database

LABELS = dict(line.split("|",1) for line in """es|Registro oficial
en|Official register
pt|Registo oficial
pt-BR|Registro oficial
ar|السجل الرسمي
cs|Oficiální registr
zh|官方登记册
da|Officielt register
sk|Oficiálny register
fil|Opisyal na rehistro
fr|Registre officiel
de|Offizielles Register
el|Επίσημο μητρώο
hi|आधिकारिक रजिस्टर
it|Registro ufficiale
ja|公式登録簿
ko|공식 등록부
nl|Officieel register
pl|Oficjalny rejestr
ro|Registrul oficial
ru|Официальный реестр
sv|Officiellt register
tr|Resmî sicil""".splitlines())

INDEX = {
    "PE":"https://apuestasdeportivas.mincetur.gob.pe/Titulares_autorizacion.html",
    "ES":"https://www.ordenacionjuego.es/operadores-juego/operadores-licencia/operadores",
    "NL":"https://kansspelautoriteit.nl/kansspelwijzer/",
    "MX":"https://www.juegosysorteos.gob.mx/es/Juegos_y_Sorteos/Juego_Ilegal_muestra",
}


def panel(user):
    lang=user.get("language")
    if lang not in LABELS:
        lang="es"
    region=(user.get("country") or "").upper()
    name=NAMES[lang].get(region[:2]) if region!="OTHER" else None
    if not name:
        return "🌐 /bienvenida", None
    heading=flag(region[:2])+" "+name
    if region in ("CA-ON","GB-GB"):
        heading+=" · "+region
    sources=directory(region)
    if not sources:
        return heading+"\n"+VIDEOS[lang][-1],None
    agency=sources[0]["name"].split(" · ")[0]
    url=INDEX.get(region,sources[0]["url"])
    body=f"{heading}\n🏛 {agency}"
    if lang=="es":
        body+="\n\nConsulta el permiso vigente y comprueba si cubre el dominio y las apuestas deportivas en línea."
        if region=="MX":
            body+="\nNo hemos verificado dominios deportivos para México."
    return body,InlineKeyboardMarkup([[inline_button(LABELS[lang],url=url)]])


async def show(update,context):
    if update.effective_chat.type!="private":
        return
    user=await database.get_user(update.effective_user.id) or {}
    body,buttons=panel(user)
    await update.effective_message.reply_text(body,reply_markup=buttons,disable_web_page_preview=True)

