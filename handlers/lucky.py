"""Welcome for LuckyGuy only. Never fall back to a regular channel post."""
import asyncio
import time
import secrets
from contextlib import suppress
from datetime import datetime, timezone, timedelta
from handlers import trials
from utils.trial_text import TRIAL, TRY
import logging
import subprocess
from telegram import InputMediaPhoto, InputMediaVideo, InlineKeyboardMarkup as Keyboard
from utils.buttons import inline_button as Button
from telegram.error import BadRequest, TelegramError
from config import GENERAL_CHANNEL_ID
from utils.lucky import PREFERRED, REGIONS, SUBREGIONS, VIDEOS, directory, flag, video_path
from utils.i18n import COUNTRIES
from utils.lucky_text import TEXT, NAMES
from utils.lucky_community import COMMUNITY
import database
from utils import intro_once, intro_card

log = logging.getLogger(__name__)
FIRST = "PE CO ES MX AR BR US GB CA PT FR DE IT PH SK CZ".split()
ORDER = FIRST + sorted(set(REGIONS) - set(FIRST), key=lambda c: REGIONS[c][0])
PAGE = 18
# Separate promotional media from the short introductory clip.
FULL = {"PE", "CO", "PT", "CZ", "SK", "DK", "SE", "PL", "DE", "FR", "GR", "ES"}
ACTIVE = {"member","administrator","creator"}
COUNTRY_PROMPT = (
    "👋 LuckyGuy  ·  🌍 1/2\n\n"
    "Select your country of residence.\n"
    "Selecciona tu país de residencia.\n"
    "请选择您的居住国家或地区。\n"
    "اختر بلد إقامتك.\n"
    "Sélectionnez votre pays de résidence.\n\n"
    "🔞 Legal age only · Solo mayores de edad\n"
    "仅限成年人 · للبالغين فقط · Adultes uniquement"
)

def button(label, key, *, style=None):
    return Button(label, callback_data="lg:" + key, style=style)

def grid(items):
    return [items[i:i+2] for i in range(0,len(items),2)]

def country_page(index=0,lang=None):
    pages = (len(ORDER)+PAGE-1)//PAGE
    index %= pages
    codes = ORDER[index*PAGE:(index+1)*PAGE]
    suffix = ":"+lang if lang else ""
    rows = grid([button(flag(c)+" "+(NAMES[lang][c] if lang else REGIONS[c][0]),"c:"+c+suffix) for c in codes])
    rows.append([button("◀",f"p:{(index-1)%pages}"+suffix),button(f"{index+1}/{pages} 🌍",f"p:{(index+1)%pages}"+suffix),
                 button("▶",f"p:{(index+1)%pages}"+suffix)])
    rows.append([button(VIDEOS[lang][4] if lang else "Seguir gratis · Continue for free","free")])
    return ("👋 LuckyGuy · 1/2\n🌍 "+TEXT[lang][0] if lang else COUNTRY_PROMPT), Keyboard(rows)

def language_page(region,lang=None):
    items = [button(v[1],"v:"+region+":"+k) for k,v in sorted(VIDEOS.items(), key=lambda pair: pair[0] != PREFERRED[region[:2]]) if video_path(k).is_file()]
    place = NAMES[lang][region[:2]] if lang else REGIONS[region[:2]][0]
    title = TEXT[lang][1] if lang else "Idioma del video · Video language"
    back = button("← 🌍","p:0:"+lang) if lang else button("← País · Country","p:0")
    return (f"🌐 LuckyGuy  ·  2/2\n{flag(region[:2])} {place}\n{title}",
            Keyboard(grid(items)+[[back,button(VIDEOS[lang][4] if lang else "Gratis · Free","free")]]))

async def verify_channel(bot):
    if not GENERAL_CHANNEL_ID:
        return False
    chat = await bot.get_chat(GENERAL_CHANNEL_ID)
    me = await bot.get_chat_member(chat.id,bot.id)
    return (chat.type == "channel" and chat.title.lower().replace(" ","") == "luckyguy"
            and me.status == "administrator" and me.api_kwargs.get("can_send_welcome_messages") is True)

async def channel_ok(ctx):
    if not ctx.bot_data.get("lucky_ready"):
        ctx.bot_data["lucky_ready"] = await verify_channel(ctx.bot)
    return ctx.bot_data["lucky_ready"]

def target(chat, uid, ctx):
    if chat.type == "private" and chat.id == uid and uid > 0:
        return dict(chat_id=uid)
    if (chat.type == "channel" and chat.id == GENERAL_CHANNEL_ID and chat.id < 0
            and uid > 0 and ctx.bot_data.get("lucky_ready") is True):
        return dict(chat_id=chat.id,api_kwargs={"ephemeral_message_parameters":{"receiver_user_id":uid}})
    raise ValueError("Unexpected welcome recipient")

def intro_languages(user,entry,page=0,selected=None):
    locale=(getattr(user,"language_code",None) or "").lower().replace("_","-")
    preferred="pt-BR" if locale=="pt-br" else locale.split("-")[0]
    if preferred=="tl":
        preferred="fil"
    if selected in VIDEOS:
        preferred=selected
    keys=sorted(VIDEOS,key=lambda k:k!=preferred)
    offset=page*8
    items=[button(VIDEOS[k][1],"intro:"+entry+":"+k,
                  style="primary")
           for k in keys[offset:offset+8]]
    rows=grid(items)
    pages=(len(keys)+7)//8
    rows.append([button(str(idx+1)+(" ●" if idx==page else ""),"langs:"+entry+":"+str(idx),
                        style="danger")
                 for idx in range(pages)])
    return ("Choose your language · Elige tu idioma\n"
            "请选择语言 · اختر لغتك · Choisissez votre langue"),Keyboard(rows)

async def outside_community(bot,uid):
    # A trial date alone says nothing about which of the five chats the person joined.
    if len(trials.CHATS)!=5 or GENERAL_CHANNEL_ID in trials.CHATS:
        return False
    async def outside(chat):
        try:
            member=await bot.get_chat_member(chat,uid,read_timeout=5,connect_timeout=5)
        except TelegramError:
            log.warning("LuckyGuy community check unavailable")
            return False
        return member.status in ("left","kicked") or (
            member.status=="restricted" and not member.is_member)
    return all(await asyncio.gather(*(outside(chat) for chat in trials.CHATS)))

async def welcome_entry(user,ctx,joined=False,verified_member=False,*,private_request=False):
    entry=await asyncio.to_thread(intro_once.channel_entry,user.id,joined,verified_member,
                                  private_request=private_request)
    if not entry and (private_request or (joined and await outside_community(ctx.bot,user.id))):
        entry=await asyncio.to_thread(intro_once.returning_card,user.id)
    if not entry:
        if joined:
            log.info("LuckyGuy repeat menu suppressed: community membership or unavailable status")
            return None
        return "LuckyGuy", Keyboard([[Button("LuckyGuy",url=f"https://t.me/{ctx.bot.username}?startapp=home")]])
    selected=await asyncio.to_thread(intro_once.preference,user.id)
    return intro_languages(user,entry,selected=selected)

def log_selector_styles(msg):
    """Inspect Telegram's echo of a test keyboard without storing callback or user data."""
    markup=getattr(msg,"reply_markup",None)
    rows=markup.inline_keyboard if markup else ()
    if not rows:
        log.info("LuckyGuy selector: no markup returned")
        return
    def styles(buttons):
        return ",".join(sorted({b.to_dict().get("style") or "default" for b in buttons}))
    log.info("LuckyGuy selector returned: languages=%s navigation=%s",
             styles(b for row in rows[:-1] for b in row),styles(rows[-1]))

async def joined(update, ctx):
    event = update.chat_member
    if not event or event.chat.id != GENERAL_CHANNEL_ID or event.chat.type != "channel":
        return
    user = event.new_chat_member.user
    if user.is_bot or event.old_chat_member.status not in ("left","kicked") or event.new_chat_member.status not in ACTIVE:
        return
    if not await channel_ok(ctx):
        log.warning("LuckyGuy welcome disabled: check channel permissions")
        return
    log.info("LuckyGuy join received")
    entry = await welcome_entry(user,ctx,joined=True)
    if not entry:
        return
    text,kb=entry
    result = await ctx.bot.send_message(**target(event.chat,user.id,ctx),text=text,reply_markup=kb)
    ctx.bot_data.setdefault("welcome_current",{})[(event.chat.id,user.id)]=identifier(result)
    log.info("LuckyGuy ephemeral accepted=%s",bool(result.api_kwargs.get("ephemeral_message_id")))
    if user.id==trials.TEST:
        log_selector_styles(result)

async def private_start(update,ctx,*,direct=False):
    """Direct Start shares the channel's card. Recovery links still verify membership."""
    user = update.effective_user
    if update.effective_chat.type != "private":
        return
    if direct:
        if update.effective_chat.id!=user.id or user.is_bot:
            return
        text,kb=await welcome_entry(user,ctx,private_request=True)
    else:
        try:
            member = await ctx.bot.get_chat_member(GENERAL_CHANNEL_ID,user.id)
        except TelegramError:
            await update.message.reply_text("LuckyGuy · No se pudo verificar tu acceso. /bienvenida")
            return
        if member.status not in ACTIVE:
            await update.message.reply_text("LuckyGuy · Solo miembros del canal · Channel members only")
            return
        text,kb = await welcome_entry(user,ctx,verified_member=True)
    result=await update.message.reply_text(text,reply_markup=kb)
    if isinstance(result.message_id,int):
        ctx.bot_data.setdefault("welcome_current",{})[(user.id,user.id)]=result.message_id

def identity(q):
    return (q.message.chat.id,q.from_user.id)

def identifier(msg):
    return msg.api_kwargs.get("ephemeral_message_id") or msg.message_id

def ephemeral(q):
    return dict(chat_id=q.message.chat.id,receiver_user_id=q.from_user.id,
                ephemeral_message_id=q.message.api_kwargs["ephemeral_message_id"])

async def retire(q,ctx):
    if q.message.chat.type=="private":
        await q.delete_message()
    else:
        await ctx.bot._post("deleteEphemeralMessage",ephemeral(q))

async def panel(query,ctx,text,kb=None,*,hide_video=True):
    chat=query.message.chat
    media=query.message.video or query.message.photo
    if media and hide_video:
        dest=target(chat,query.from_user.id,ctx)
        if chat.type=="channel":
            dest["api_kwargs"]["ephemeral_message_parameters"]["callback_query_id"]=query.id
        result=await ctx.bot.send_message(**dest,text=text,reply_markup=kb)
        await replace_previous(query,ctx,result)
        return result
    if chat.type=="private":
        if media:
            return await query.edit_message_caption(caption=text,reply_markup=kb)
        return await query.edit_message_text(text,reply_markup=kb)
    data=ephemeral(query)
    if kb:
        data["reply_markup"]=kb.to_dict()
    if media:
        return await ctx.bot._post("editEphemeralMessageCaption",dict(data,caption=text))
    return await ctx.bot._post("editEphemeralMessageText",dict(data,text=text))

async def replace_previous(q,ctx,result):
    if not identifier(result):
        return
    ctx.bot_data.setdefault("welcome_current",{})[identity(q)]=identifier(result)
    try:
        await retire(q,ctx)
    except TelegramError:
        log.info("Previous selector no longer available")

async def deliver(ctx,dest,path,caption,kb,query):
    # Telegram supports changing the media in an existing ephemeral message.
    # A text-only message may require an initial sendVideo on some clients.
    async with ctx.bot_data.setdefault("lucky_uploads",asyncio.Semaphore(2)):
        with path.open("rb") as src:
            media=InputMediaVideo(src,caption=caption,supports_streaming=True)
            if query.message.chat.type=="private":
                return await query.edit_message_media(media=media,reply_markup=kb,write_timeout=180,read_timeout=90)
            try:
                return await ctx.bot._post("editEphemeralMessageMedia",dict(
                    **ephemeral(query),media=media,reply_markup=kb.to_dict()),write_timeout=180,read_timeout=90)
            except BadRequest as exc:
                reason=str(exc).lower().replace("_"," ")
                if "not modified" in reason:
                    return
                if query.message.video or "not found" in reason:
                    raise
                log.info("LuckyGuy initial media edit unavailable: %s",reason[:80])
    result=await send_initial(ctx,dest,path,caption,kb)
    await replace_previous(query,ctx,result)

async def send_initial(ctx,dest,path,caption,kb):
    cache = ctx.bot_data.setdefault("lucky_media",{})
    key = (path.name,path.stat().st_mtime_ns)
    async with ctx.bot_data.setdefault("lucky_uploads",asyncio.Semaphore(2)):
        async def send(media):
            return await ctx.bot.send_video(**dest,video=media,caption=caption,reply_markup=kb,
                    supports_streaming=True,write_timeout=180,read_timeout=90)
        if key in cache:
            try:
                return await send(cache[key])
            except BadRequest as exc:
                if "file" not in str(exc).lower():
                    raise
                cache.pop(key,None)
        with path.open("rb") as src:
            result = await send(src)
        if result.video:
            cache[key] = result.video.file_id
        return result

def video_menu(region,key):
    country = region[:2]
    _,name,welcome,_,free,_ = VIDEOS[key]
    caption = f"👋 {welcome} · LuckyGuy\n{flag(country)} {NAMES[key][country]} · {name}"
    rows = [[button(TRY[key],"community:"+region+":"+key)],[button(free,"free")],
            [button("🌐 "+name,"r:"+region+":"+key),button("🌍 "+flag(country),"p:0:"+key)]]
    return caption,Keyboard(rows)


def trial_details(uid, region, key, end=None):
    terms,_,until,_,_,test = TRIAL[key]
    if key=="es":
        duration = ("Tus 7 días cuentan desde el primer canje." if end else
                    "Tus 7 días empiezan cuando confirmes.")
        rule = ("Cuenta de prueba. Puedes repetir el canje cuando venza." if uid==trials.TEST
                else "Una sola prueba por cuenta.")
        body = (f"🎁 7 días gratis en toda la comunidad\n{duration}\n\n"
                f"📌 Condiciones\n• {rule}\n"
                "• Salir y volver no reinicia el plazo.\n"
                "• Al vencer, el acceso de prueba termina sin cobros automáticos.")
    else:
        import re
        lines=re.split(r"(?<=[.!。।])\s*",terms.strip())
        body="🎁 "+lines[0]+"\n\n"+"\n".join("• "+line for line in lines[1:] if line)
        if uid==trials.TEST:
            body+="\n🧪 "+test
    if end:
        dt=datetime.fromtimestamp(end,timezone.utc)
        stamp=dt.strftime("%Y-%m-%d · %H:%M UTC")
        if key=="es":
            if region=="PE":
                dt=dt.astimezone(timezone(timedelta(hours=-5)))
            months="enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
            stamp=f"{dt.day} de {months[dt.month-1]} de {dt.year} · {dt:%H:%M} "+("(Lima)" if region=="PE" else "UTC")
        body+="\n\n📅 "+until+"\n"+stamp
    return body


async def trial_menu(ctx,uid,region,key,token=None):
    _,confirm,_,used,error,_ = TRIAL[key]
    end=await trials.expiry(uid)
    active=end>time.time()
    heading=COMMUNITY[key][0]
    show_stars=False
    rows=[]
    if end and not active and uid!=trials.TEST:
        body=used
        show_stars=True
    elif active or (token and ctx.user_data.get("offer")== (uid,region,key,token)):
        try:
            end,links=await trials.prepare(ctx.bot,uid)
            body=trial_details(uid,region,key,end)
            if key=="es":
                heading="Tu acceso a la comunidad"
            rows=[[Button(COMMUNITY[key][0],url=links[0][1])]] if links else []
            if not links:
                body=used
                show_stars=True
            ctx.user_data.pop("offer",None)
        except (RuntimeError,TelegramError):
            log.warning("Trial invitation unavailable")
            body=error
            rows=[[button("↻ "+TEXT[key][2],f"community:{region}:{key}")]]
    else:
        token=secrets.token_hex(6)
        ctx.user_data["offer"]=(uid,region,key,token)
        show_stars=True
        heading=TRY[key]
        body=trial_details(uid,region,key)
        rows=[[button("🎁 "+confirm,f"claim:{region}:{key}:{token}")]]
    if show_stars:
        rows.append([button("⭐ Telegram Stars · "+COMMUNITY[key][1],"stars:"+key)])
    rows.extend([[button("← "+COMMUNITY[key][3],"back:"+region+":"+key)],[button(VIDEOS[key][4],"free")]])
    return "👥 "+heading+"\n\n"+body,Keyboard(rows)


async def callback(update,ctx):
    q = update.callback_query
    user, msg = q.from_user, q.message
    if not msg or user.is_bot:
        return
    chat = msg.chat
    if chat.type != "private":
        if (chat.type != "channel" or chat.id != GENERAL_CHANNEL_ID
                or not msg.api_kwargs.get("ephemeral_message_id") or not await channel_ok(ctx)):
            return
    dest = target(chat,user.id,ctx)
    if chat.type == "channel":
        dest["api_kwargs"]["ephemeral_message_parameters"]["callback_query_id"] = q.id
    parts = q.data.split(":")[1:]
    if user.id==trials.TEST and parts and parts[0] in ("langs","intro") and not msg.photo:
        log_selector_styles(msg)
    if len(parts)==2 and parts[0]=="stars" and parts[1] in COMMUNITY:
        return await q.answer(COMMUNITY[parts[1]][2],show_alert=True)
    await q.answer()
    key=identity(q)
    current=ctx.bot_data.setdefault("welcome_current",{})
    busy=ctx.bot_data.setdefault("welcome_busy",set())
    if key in busy:
        return
    if key in current and current[key]!=identifier(msg):
        with suppress(TelegramError):
            await retire(q,ctx)
        return
    busy.add(key)
    try:
        await handle_selection(q,ctx,dest,parts)
    except BadRequest as exc:
        if not any(x in str(exc).lower().replace("_"," ") for x in ("not modified","not found","query is too old")):
            raise
    finally:
        busy.discard(key)

GIFT_ICON = "5203996991054432397"

def gift_keyboard(url, change, *, animated=False, probe=False):
    # Telegram requires a text field. Keep the standard gift visible until
    # the channel response confirms Telegram retained the custom icon.
    label = "\u2060" if animated else "🎁"
    icon = {"icon_custom_emoji_id": GIFT_ICON} if animated or probe else {}
    return Keyboard([[Button(label,url=url,style="danger",api_kwargs=icon)], [change]])

async def check_channel_gift(q,ctx,dest,picture,url,change,static):
    """Check the test user's own requested card. Never post to the channel feed."""
    params=dest.get("api_kwargs",{}).get("ephemeral_message_parameters",{})
    if (not trials.TEST or q.from_user.id!=trials.TEST or dest.get("chat_id")!=GENERAL_CHANNEL_ID
            or params.get("receiver_user_id")!=trials.TEST or params.get("callback_query_id")!=q.id):
        return False
    try:
        result=await ctx.bot.send_photo(**dest,photo=picture,filename="LuckyGuy.jpg",
                                        reply_markup=gift_keyboard(url,change,probe=True))
    except BadRequest:
        log.info("LuckyGuy gift: test card rejected, retaining standard gift")
        return False
    await replace_previous(q,ctx,result)
    rows=result.reply_markup.inline_keyboard if result.reply_markup else ()
    retained=bool(rows and rows[0] and rows[0][0].to_dict().get("icon_custom_emoji_id")==GIFT_ICON)
    ctx.bot_data["channel_gift"]=False
    if not retained:
        log.info("LuckyGuy gift: %s", "icon stripped" if rows else "no keyboard returned")
        return True
    data=dict(chat_id=q.message.chat.id,receiver_user_id=q.from_user.id,
              ephemeral_message_id=identifier(result))
    try:
        await ctx.bot._post("editEphemeralMessageReplyMarkup",dict(
            **data,reply_markup=gift_keyboard(url,change,animated=True).to_dict()))
    except TelegramError:
        log.info("LuckyGuy gift: icon-only button unavailable")
        with suppress(TelegramError):
            await ctx.bot._post("editEphemeralMessageReplyMarkup",dict(**data,reply_markup=static.to_dict()))
    else:
        ctx.bot_data["channel_gift"]=True
        log.info("LuckyGuy gift: channel accepted animated icon")
    return True

async def intro_photo(q,ctx,dest,entry,key):
    user=q.from_user
    if not await asyncio.to_thread(intro_once.choose,user.id,entry,key):
        return
    url=f"https://t.me/{ctx.bot.username}?startapp={entry}"
    change=button("⇄ "+intro_card.CHANGE[key],"langs:"+entry+":0",style="primary")
    kb=gift_keyboard(url,change)
    fallback=VIDEOS[key][2]+" · "+intro_card.display_name(user)
    async with ctx.bot_data.setdefault("intro_renders",asyncio.Semaphore(2)):
        try:
            picture=await asyncio.to_thread(intro_card.render,user,key)
        except (OSError,subprocess.SubprocessError,ValueError):
            log.warning("LuckyGuy card rendering unavailable")
            return await panel(q,ctx,fallback,kb)
    if not await asyncio.to_thread(intro_once.editable,user.id,entry):
        return
    media=InputMediaPhoto(picture,filename="LuckyGuy.jpg")
    if q.message.chat.type=="private":
        return await q.edit_message_media(media=media,reply_markup=kb)
    if user.id==trials.TEST and ctx.bot_data.get("channel_gift") is None:
        if await check_channel_gift(q,ctx,dest,picture,url,change,kb):
            return
    if ctx.bot_data.get("channel_gift"):
        try:
            return await ctx.bot._post("editEphemeralMessageMedia",dict(
                **ephemeral(q),media=media,reply_markup=gift_keyboard(url,change,animated=True).to_dict()))
        except BadRequest as exc:
            if any(s in str(exc).lower().replace("_"," ") for s in ("not modified","not found")):
                return
            ctx.bot_data["channel_gift"]=False
            log.info("LuckyGuy gift: reverting to standard gift")
    try:
        return await ctx.bot._post("editEphemeralMessageMedia",dict(
            **ephemeral(q),media=media,reply_markup=kb.to_dict()))
    except BadRequest as exc:
        reason=str(exc).lower().replace("_"," ")
        if "not modified" in reason or "not found" in reason:
            return
        # Some clients require a photo post before replacing a text-only notice.
        # dest is always scoped to this user and their Telegram callback.
        try:
            result=await ctx.bot.send_photo(**dest,photo=picture,filename="LuckyGuy.jpg",reply_markup=kb)
        except BadRequest:
            return await panel(q,ctx,fallback,kb)
        await replace_previous(q,ctx,result)

async def handle_selection(q,ctx,dest,parts):
    user,msg=q.from_user,q.message
    chat=msg.chat
    if len(parts)==3 and parts[0] in ("langs","intro"):
        op,entry,choice=parts
        if op=="langs" and choice in ("0","1","2") and await asyncio.to_thread(intro_once.editable,user.id,entry):
            selected=await asyncio.to_thread(intro_once.preference,user.id)
            prompt,kb=intro_languages(user,entry,int(choice),selected)
            return await panel(q,ctx,prompt,kb)
        if op=="intro" and choice in VIDEOS:
            return await intro_photo(q,ctx,dest,entry,choice)
        return
    lang = None
    if len(parts)==3 and parts[0] in ("p","c","r") and parts[2] in VIDEOS:
        lang = parts.pop()
    elif len(parts)==2 and parts[0] in ("p","r") and msg.video:
        profile = await database.get_user(user.id)
        if profile and profile["language"] in VIDEOS:
            lang = profile["language"]
    if parts == ["free"]:
        ctx.bot_data.get("welcome_current",{}).pop(identity(q),None)
        if chat.type == "channel":
            trials.forget_card(ctx,user.id,msg.api_kwargs["ephemeral_message_id"])
            await ctx.bot._post("deleteEphemeralMessage",dict(chat_id=chat.id,receiver_user_id=user.id,
                   ephemeral_message_id=msg.api_kwargs["ephemeral_message_id"]))
        else:
            await q.delete_message()
        return
    if len(parts)==2 and parts[0]=="p" and parts[1].isdigit():
        return await panel(q,ctx,*country_page(int(parts[1]),lang))
    valid = set(REGIONS) | {v[0] for v in SUBREGIONS.values()}
    if ((len(parts)==3 and parts[0] in ("community","back")) or
            (len(parts)==4 and parts[0]=="claim")) and parts[1] in valid and parts[2] in VIDEOS:
        if parts[0]=="back":
            caption,kb=video_menu(parts[1],parts[2])
        else:
            caption,kb=await trial_menu(ctx,user.id,parts[1],parts[2],parts[3] if len(parts)==4 else None)
        if not msg.video and parts[0]=="back":
            path=video_path(parts[2])
            if parts[1] not in FULL:
                path=path.parent/"intro"/path.name
            await deliver(ctx,dest,path,caption,kb,q)
            trials.forget_card(ctx,user.id,identifier(msg))
            return
        access=bool(kb.inline_keyboard[0][0].url)
        result=await panel(q,ctx,caption,kb,hide_video=access)
        if access and chat.type=="channel":
            trials.remember_card(ctx,user.id,identifier(result) if msg.video else identifier(msg))
        return
    if len(parts)==2 and parts[0]=="c" and parts[1] in SUBREGIONS:
        code,label = SUBREGIONS[parts[1]]
        suffix = ":"+lang if lang else ""
        if lang and code=="GB-GB":
            label = "ENG / SCO / WAL"
        return await panel(q,ctx,"📍 "+(NAMES[lang][parts[1]] if lang else "Región · Region"),
                 Keyboard([[button(label,"r:"+code+suffix)],
                [button(TEXT[lang][6] if lang else "Otra · Other","r:"+parts[1]+suffix)],[button("←","p:0"+suffix)]]))
    if len(parts)==2 and parts[0] in ("c","r") and parts[1] in valid:
        return await panel(q,ctx,*language_page(parts[1],lang))
    if len(parts)!=3 or parts[0]!="v" or parts[1] not in valid or parts[2] not in VIDEOS:
        return
    _,region,key = parts
    country = region[:2]
    path = video_path(key)
    if region not in FULL:
        path = path.parent/"intro"/path.name
    if not path.is_file():
        return await panel(q,ctx,*language_page(region,key))
    await database.register_user(user.id,user.username)
    currency = REGIONS[country][1] or "USD"
    symbol = COUNTRIES.get(country,{}).get("currency_symbol",currency)
    await database.update_user_preferences(user.id,region,key,currency,symbol)
    name = VIDEOS[key][1]
    caption,kb = video_menu(region,key)
    try:
        await deliver(ctx,dest,path,caption,kb,q)
        log.info("LuckyGuy video delivered: %s",key)
    except (TelegramError,OSError) as exc:
        log.warning("LuckyGuy video %s: %s %s",key,type(exc).__name__,str(exc)[:120] if isinstance(exc,BadRequest) else "")
        retry = TEXT[key][2]
        return await panel(q,ctx,"⚠️ 🎬 "+name+" · "+retry,Keyboard([[button("↻ "+retry,":".join(parts))],
            [button("← 🌍","p:0:"+key),button("🌐 "+TEXT[key][1],"r:"+region+":"+key)]]))


async def join_menu(update,ctx,profile):
    if profile["country"] not in COUNTRIES or profile["country"]=="OTHER":
        return await private_start(update,ctx)
    lang = profile["language"]
    region = profile["country"]
    if lang not in VIDEOS or region[:2] not in REGIONS:
        return await private_start(update,ctx)
    caption,kb = await trial_menu(ctx,update.effective_user.id,region,lang)
    await update.message.reply_text(caption,reply_markup=kb)
