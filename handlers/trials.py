"""Single-use community trials, independent of the public channel and Stars."""
import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from contextlib import suppress
from telegram.error import TelegramError
import database
from config import GENERAL_CHANNEL_ID

log = logging.getLogger(__name__)
TEST = int(os.getenv("TRIAL_TEST_USER_ID","0"))
CHATS = dict(zip((int(x) for x in os.getenv("TRIAL_CHAT_IDS","").split(",") if x),
                 ("General","Giveaways","Big Odds","Ladder Challenges","Live Bets")))
WEEK = 7*86400
lock = asyncio.Lock()
MEMBERS = {"member","administrator","creator"}

def remember_card(ctx,uid,message_id):
    ctx.bot_data.setdefault("trial_cards",{})[uid]=(message_id,time.monotonic())

def forget_card(ctx,uid,message_id):
    cards=ctx.bot_data.get("trial_cards",{})
    if uid in cards and cards[uid][0]==message_id:
        cards.pop(uid,None)

async def dismiss_card(ctx,uid):
    cards=ctx.bot_data.get("trial_cards",{})
    card=cards.pop(uid,None)
    # Telegram may reuse ephemeral identifiers after the original expires.
    if card and time.monotonic()-card[1]<300:
        with suppress(TelegramError):
            await ctx.bot._post("deleteEphemeralMessage",dict(chat_id=GENERAL_CHANNEL_ID,
                receiver_user_id=uid,ephemeral_message_id=card[0]))

async def init():
    async with database.get_db() as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS trials (
           uid INTEGER PRIMARY KEY, started INTEGER NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS trial_chats (
           uid INTEGER, chat INTEGER, link TEXT UNIQUE, managed INTEGER DEFAULT 0,
           PRIMARY KEY(uid,chat));
        CREATE TABLE IF NOT EXISTS community_changes (
           uid INTEGER PRIMARY KEY, revision INTEGER NOT NULL);
        """)
        await db.commit()

async def one(sql,*args):
    async with database.get_db() as db:
        async with db.execute(sql,args) as cur:
            return await cur.fetchone()

async def write(sql,*args):
    async with database.get_db() as db:
        await db.execute(sql,args)
        await db.commit()

async def expiry(uid):
    row = await one("SELECT expires FROM trials WHERE uid=?",uid)
    return row[0] if row else 0

async def claim(uid,now):
    # Atomic even if an old confirmation is tapped twice. Test account may
    # repeat after expiry. Re-entry never extends an active period.
    await write("""INSERT INTO trials(uid,started,expires) VALUES(?,?,?)
        ON CONFLICT(uid) DO UPDATE SET started=excluded.started,expires=excluded.expires
        WHERE trials.uid=? AND trials.expires<=excluded.started""",uid,now,now+WEEK,TEST)
    return await expiry(uid)

async def prepare(bot,uid):
    async with lock:
        now = int(time.time())
        end = await expiry(uid)
        if end and end<=now and uid!=TEST:
            return end,[]
        if len(CHATS)!=5 or GENERAL_CHANNEL_ID in CHATS:
            raise RuntimeError("Invalid trial destinations")
        if (await bot.get_chat_member(GENERAL_CHANNEL_ID,uid)).status not in MEMBERS:
            raise RuntimeError("Channel membership required")
        general=next(chat for chat,title in CHATS.items() if title=="General")
        member=await bot.get_chat_member(general,uid)
        if member.status not in MEMBERS | {"left"}:
            raise RuntimeError("Restricted membership")
        # Record which chats were not already held. This also covers joins
        # missed during downtime. Never turn a pre-existing access into a trial.
        if end<=now:
            others=[c for c in CHATS if c!=general]
            states=await asyncio.gather(*(bot.get_chat_member(c,uid) for c in others))
            snapshot=dict(zip(others,states))
            snapshot[general]=member
            for chat,state in snapshot.items():
                await write("""INSERT INTO trial_chats(uid,chat,managed) VALUES(?,?,?)
                    ON CONFLICT(uid,chat) DO UPDATE SET managed=excluded.managed,link=NULL""",
                    uid,chat,int(state.status=="left"))
        if member.status in MEMBERS:
            url = "https://t.me/c/"+str(general)[4:]+"/1"
        else:
            saved=await one("SELECT link FROM trial_chats WHERE uid=? AND chat=?",uid,general)
            if saved and saved[0] and end>now:
                url=saved[0]
            else:
                until=end if end>now else now+WEEK
                link=await bot.create_chat_invite_link(chat_id=general,name="LuckyGuy trial",
                    creates_join_request=True,expire_date=datetime.fromtimestamp(until,timezone.utc))
                url=link.invite_link
                await write("""INSERT INTO trial_chats(uid,chat,link) VALUES(?,?,?)
                    ON CONFLICT(uid,chat) DO UPDATE SET link=excluded.link""",uid,general,url)
        return await claim(uid,now),[("General",url)]

async def request(update,ctx):
    req=update.chat_join_request
    chat=req.chat.id
    if CHATS.get(chat)!="General" or not req.invite_link:
        return
    uid=req.from_user.id
    async with lock:
        owner=await one("SELECT uid FROM trial_chats WHERE chat=? AND link=?",chat,req.invite_link.invite_link)
        if not owner:
            return
        if owner[0]!=uid or await expiry(uid)<=time.time():
            await req.decline()
            return
        if (await ctx.bot.get_chat_member(chat,uid)).status!="left":
            return
        await req.approve()
        await write("UPDATE trial_chats SET managed=1 WHERE uid=? AND chat=?",uid,chat)
    await dismiss_card(ctx,uid)

async def membership(update,ctx):
    event=update.chat_member
    if not event or event.chat.id not in CHATS:
        return
    uid=event.new_chat_member.user.id
    if event.new_chat_member.user.is_bot or event.chat.id==GENERAL_CHANNEL_ID:
        return
    # Wake the Mini App's membership check even on exits and non-trial joins.
    await write("""INSERT INTO community_changes(uid,revision) VALUES(?,1)
                   ON CONFLICT(uid) DO UPDATE SET revision=revision+1""",uid)
    async with lock:
        if event.new_chat_member.status in ("administrator","creator"):
            await write("UPDATE trial_chats SET managed=0 WHERE uid=? AND chat=?",uid,event.chat.id)
            return
        if event.new_chat_member.status!="member" or event.old_chat_member.status not in ("left","kicked"):
            return
        trial=await one("SELECT started,expires FROM trials WHERE uid=?",uid)
        if not trial or event.date.timestamp()<trial[0]:
            return
        # Native community joins have no per-chat invitation. An unrelated
        # invitation or a direct addition by an admin isn't a trial admission.
        if event.invite_link:
            owner=await one("SELECT uid FROM trial_chats WHERE chat=? AND link=?",
                            event.chat.id,event.invite_link.invite_link)
            if not owner or owner[0]!=uid:
                await write("UPDATE trial_chats SET managed=0 WHERE uid=? AND chat=?",uid,event.chat.id)
                return
        elif event.from_user.id not in (uid,ctx.bot.id):
            await write("UPDATE trial_chats SET managed=0 WHERE uid=? AND chat=?",uid,event.chat.id)
            return
        if trial[1]<event.date.timestamp():
            return
        await write("""INSERT INTO trial_chats(uid,chat,managed) VALUES(?,?,1)
                       ON CONFLICT(uid,chat) DO UPDATE SET managed=1""",uid,event.chat.id)

async def expire(bot):
    async with database.get_db() as db:
        async with db.execute("""SELECT t.uid,c.chat FROM trials t JOIN trial_chats c USING(uid)
            WHERE c.managed=1 AND t.expires<=?""",(int(time.time()),)) as cur:
            due=await cur.fetchall()
    for uid,chat in due:
        if chat not in CHATS or chat==GENERAL_CHANNEL_ID:
            continue
        async with lock:
            if not await one("SELECT 1 FROM trial_chats WHERE uid=? AND chat=? AND managed=1",uid,chat):
                continue
            if await expiry(uid)>time.time():
                continue
            try:
                paid=await one("SELECT has_paid FROM users WHERE user_id=?",uid)
                if uid!=TEST and not (paid and paid[0]):
                    member=await bot.get_chat_member(chat,uid)
                    if member.status=="member":
                        # Remove only trial admissions, without a permanent ban.
                        await bot.unban_chat_member(chat_id=chat,user_id=uid,only_if_banned=False)
                await write("UPDATE trial_chats SET managed=0 WHERE uid=? AND chat=?",uid,chat)
            except TelegramError:
                log.warning("Trial expiry will retry")

async def watch(bot):
    while True:
        try:
            await expire(bot)
        except Exception:
            log.exception("Trial expiry failed")
        await asyncio.sleep(60)

async def stop(app):
    task=app.bot_data.get("trial_watch")
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

