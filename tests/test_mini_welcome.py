import json
import tempfile
import sqlite3
from pathlib import Path
from utils import intro_once
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from types import SimpleNamespace
from unittest.mock import patch,AsyncMock

from handlers import lucky
from tools import live_preview as live, mini_welcome as welcome
from tests.test_regional_access import signed

class Integration(unittest.TestCase):
    def test_owner_gift_checks_membership_without_claiming_a_trial(self):
        with patch.dict(live.ENV,{"ADMIN_CHAT_ID":"701"}),patch.object(live,"SECRET",b"test"), \
             patch.object(live,"preference",side_effect=lambda *a:dict(language="es",scope="demo",
                          welcome=dict(launch=True,end=0))),patch.object(live,"membership") as lookup:
            for state in ["member","outside","unknown"]:
                lookup.return_value=state
                session=live.session(signed(701).decode(),None)
                lookup.assert_called_with(701,fresh=True)
                self.assertEqual(session["welcome"]["launch"],state!="member")
                self.assertEqual("scope" in session,state=="member")
                self.assertEqual(session["welcome"]["end"],0)
            lookup.reset_mock()
            self.assertTrue(live.session(signed(702).decode(),None)["welcome"]["launch"])
            lookup.assert_not_called()

    def test_exit_invalidates_panel(self):
        with tempfile.TemporaryDirectory() as d, patch.object(welcome,"DB",Path(d)/"db"), \
             patch.object(live,"_memberships",{}),patch.object(welcome,"community_state",AsyncMock(
                 side_effect=["member","member","outside","member"])) as lookup:
            with sqlite3.connect(welcome.DB) as db:
                db.execute("CREATE TABLE community_changes(uid INTEGER PRIMARY KEY,revision INTEGER)")
                db.execute("INSERT INTO community_changes VALUES(21,1)")
                self.assertEqual(live.membership(21),"member")
                self.assertEqual(live.membership(21),"member")
                lookup.assert_awaited_once()
                for state in ("member","outside","member"):
                    db.execute("UPDATE community_changes SET revision=revision+1 WHERE uid=21")
                    db.commit()
                    self.assertEqual(live.membership(21),state)
            db.close()

    def test_isolated_test_account_reset(self):
        import time
        with tempfile.TemporaryDirectory() as d,patch.object(intro_once,"DB",Path(d)/"db"), \
             patch.object(welcome,"DB",intro_once.DB),patch.object(live,"TESTERS",{501,502}), \
             patch.object(live,"TEST_ACCOUNT",501),patch.object(live,"SECRET",b"test"):
            with intro_once.connection() as db:
                db.execute("CREATE TABLE trials(uid INTEGER, expires INTEGER)")
            before=live.preference(signed(501).decode())["scope"]
            other=live.preference(signed(502).decode())["scope"]
            with intro_once.connection() as db:
                db.execute("CREATE TABLE mini_test_reset(uid INTEGER PRIMARY KEY,reset_at INTEGER NOT NULL)")
                db.execute("INSERT INTO mini_test_reset VALUES(501,?)",(int(time.time()),))
            with self.assertRaises(ValueError):
                live.preference(signed(501).decode())
            entry=intro_once.channel_entry(501,True)
            with self.assertRaises(ValueError):
                live.preference(signed(501,age=60,entry=entry).decode())
            fresh=live.preference(signed(501,entry=entry).decode(),"PE")
            self.assertNotEqual(before,fresh["scope"])
            self.assertTrue(fresh["welcome"]["launch"])
            self.assertEqual(fresh["welcome"]["end"],0)
            intro_once.consume(501,entry)
            self.assertEqual(live.preference(signed(501).decode())["scope"],fresh["scope"])
            self.assertEqual(live.preference(signed(502).decode())["scope"],other)

    def test_channel_member_access(self):
        self.enterContext(patch.object(welcome,"community_state",AsyncMock(return_value="member")))
        with tempfile.TemporaryDirectory() as d,patch.object(intro_once,"DB",Path(d)/"db"), \
             patch.object(welcome,"DB",intro_once.DB),patch.object(live,"TESTERS",set()),patch.object(live,"SECRET",b"test"), \
             live.ThreadingHTTPServer(("127.0.0.1",0),live.Preview) as server:
            with intro_once.connection() as db:
                db.execute("CREATE TABLE trials(uid INTEGER, expires INTEGER)")
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                entry=intro_once.channel_entry(501,True)
                def post(route,uid=501,start=entry):
                    req=Request("http://127.0.0.1:"+str(server.server_port)+route,data=signed(uid,entry=start),
                                headers={"X-Forwarded-For":"190.40.0.1"})
                    with urlopen(req,timeout=5) as res:
                        return json.load(res)
                session=post("/session")
                self.assertFalse(session["tester"])
                self.assertNotIn("ipCountry",session)
                self.assertTrue(session["welcome"]["launch"])
                self.assertEqual(session["language"],"es")
                self.assertNotIn("welcome",post("/session",502))
                self.assertNotIn("welcome",post("/session",start="live"))
                for route,uid in [("/welcome/membership",502),("/welcome/video",502),("/welcome/offer",502),("/national/PE",501),("/region/PE",501)]:
                    with self.assertRaises(HTTPError) as error:
                        post(route,uid)
                    self.assertEqual(error.exception.code,403)
                self.assertEqual(len(post("/welcome/video")["sources"]),23)
                self.assertTrue(post("/welcome/seen")["ok"])
                self.assertTrue(post("/welcome/language/fr")["ok"])
                self.assertTrue(post("/session")["welcome"]["launch"])
                self.assertEqual(post("/session")["language"],"fr")
                self.assertTrue(post("/welcome/seen")["ok"])
                self.assertEqual(len(post("/welcome/video")["sources"]),23)
                for other in ("live","home","welcome_wrong"):
                    self.assertFalse(post("/session",start=other)["welcome"]["launch"])
                    with self.assertRaises(HTTPError):
                        post("/welcome/video",start=other)
                with intro_once.connection() as db:
                    db.execute("INSERT INTO trials VALUES(501,1)")
                with patch.object(welcome,"community_state",AsyncMock(return_value="outside")) as check:
                    state=post("/session")["welcome"]
                    self.assertFalse(state["launch"])
                    self.assertEqual(state["membership"],"outside")
                    self.assertEqual(post("/session",start="live")["welcome"]["membership"],"outside")
                    self.assertEqual(check.await_count,2)
                    check.return_value="member"
                    self.assertEqual(post("/welcome/membership",start="live"),{"membership":"member"})
                with self.assertRaises(HTTPError) as error:
                    post("/welcome/video")
                self.assertEqual(error.exception.code,403)
            finally:
                server.shutdown()
                thread.join()

    def test_signed_entry_and_ip(self):
        with tempfile.TemporaryDirectory() as d, patch.object(intro_once,"DB",Path(d)/"db"), \
             patch.object(welcome,"DB",intro_once.DB),patch.object(live,"SECRET",b"test"),patch.object(live,"TESTERS",{101}):
            with intro_once.connection() as db:
                db.execute("CREATE TABLE trials (uid INTEGER,expires INTEGER)")
            entry=intro_once.channel_entry(101,True)
            raw=signed(101,entry=entry).decode()
            self.assertEqual(live.preference(raw,"PE")["language"],"es")
            self.assertTrue(live.preference(raw,"PE")["welcome"]["launch"])
            self.assertFalse(live.preference(signed(101,entry="live").decode(),"PE")["welcome"]["launch"])
            with self.assertRaises(ValueError):
                live.preference(raw.replace(entry,"home"),"PE")
            intro_once.consume(101,entry)
            self.assertTrue(live.preference(raw,"PE")["welcome"]["launch"])

    def test_video_ranges_and_private_directory(self):
        self.enterContext(patch.object(live,"membership",return_value="member"))
        with patch.object(live,"SECRET",b"test"),patch.object(live,"TESTERS",{101}),live.ThreadingHTTPServer(("127.0.0.1",0),live.Preview) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            base="http://127.0.0.1:"+str(server.server_port)
            for lang in welcome.VIDEOS:
                for country in ("PE","AR"):
                    route=welcome.media_token(live.SECRET,lang,country)
                    path=welcome.video_path(lang)
                    if country=="AR":
                        path=path.parent/"intro"/path.name
                    req=Request(base+route,headers={"Range":"bytes=0-255"})
                    with urlopen(req,timeout=3) as reply:
                        self.assertEqual(reply.status,206)
                        self.assertEqual(reply.headers["Content-Range"],"bytes 0-255/"+str(path.stat().st_size))
                        with path.open("rb") as src:
                            self.assertEqual(reply.read(),src.read(256))
            for req,expected in [(Request(base+route+"0"),403),
                  (Request(base+route,headers={"Range":"bytes=1000000000-"}),416),
                  (Request(base+"/national/PE",data=signed(101,3800)),403),
                  (Request(base+"/national/AR",data=signed(102)),403),
                  (Request(base+"/welcome/claim/PE/es/xxx",data=signed(102)),403)]:
                with self.assertRaises(HTTPError) as error:
                    urlopen(req,timeout=3)
                self.assertEqual(error.exception.code,expected)
            with urlopen(Request(base+"/national/AR",data=signed(101))) as res:
                brands=json.load(res)
                self.assertEqual(len(brands),16)
                self.assertEqual(len(next(x for x in brands if x["name"]=="Stake")["sites"]),2)
            self.assertEqual(len(live.NATIONAL),72)
            self.assertTrue(set(live.NATIONAL).issubset(welcome.REGIONS))
            self.assertEqual(sum(map(len,live.NATIONAL.values())),413)
            server.shutdown()
            thread.join()

    def test_languages(self):
        self.assertEqual(welcome.language("es","en-US"),"es")
        self.assertEqual(welcome.language(None,"pt-BR"),"pt-BR")
        self.assertEqual(welcome.language(None,"zh-Hans"),"zh")
        self.assertEqual(welcome.language(None,"tl-PH"),"fil")
        self.assertEqual(welcome.language(None,"zz"),"en")

class Trial(unittest.IsolatedAsyncioTestCase):
    async def test_community_state(self):
        chats=dict.fromkeys(range(1,6),"chat")
        with patch.object(welcome.trials,"CHATS",chats),patch.object(welcome,"Bot") as bot:
            member=bot.return_value.__aenter__.return_value.get_chat_member
            left=SimpleNamespace(status="left")
            for last,expected in [(left,"outside"),(SimpleNamespace(status="member"),"member"),
                                  (welcome.TelegramError("unavailable"),"unknown")]:
                member.side_effect=[left]*4+[last]
                self.assertEqual(await welcome.community_state(456,"test"),expected)

    async def test_private_start_matches_channel(self):
        from handlers import user_handlers
        user=SimpleNamespace(id=888,username="fixture",first_name="R",last_name="C",
                             language_code="es",is_bot=False)
        chat=SimpleNamespace(type="private",id=user.id)
        msg=SimpleNamespace(chat=chat,api_kwargs={},message_id=30,photo=[],video=None)
        reply=AsyncMock(return_value=msg)
        upd=SimpleNamespace(effective_chat=chat,effective_user=user,message=SimpleNamespace(reply_text=reply))
        bot=SimpleNamespace(username="fixture_bot",send_photo=AsyncMock(),get_chat_member=AsyncMock(),
                            send_message=AsyncMock(return_value=SimpleNamespace(message_id=31,api_kwargs={})))
        ctx=SimpleNamespace(args=[],bot_data={},bot=bot)
        with tempfile.TemporaryDirectory() as d,patch.object(intro_once,"DB",Path(d)/"db"), \
             patch.object(lucky.database,"register_user",AsyncMock()), \
             patch.object(lucky.intro_card,"render",return_value=b"image") as render:
            await user_handlers.cmd_start(upd,ctx)
            reply.assert_awaited_once()
            entry=intro_once.channel_entry(user.id)
            prompt,keyboard=lucky.intro_languages(user,entry)
            reply.assert_awaited_with(prompt,reply_markup=keyboard)
            bot.get_chat_member.assert_not_awaited()
            bot.send_photo.assert_not_awaited()
            render.assert_not_called()
            self.assertFalse(intro_once.eligible(999,entry))
            q=SimpleNamespace(message=msg,from_user=user,data=keyboard.inline_keyboard[0][0].callback_data,
                              answer=AsyncMock(),edit_message_media=AsyncMock(),delete_message=AsyncMock())
            upd.callback_query=q
            await lucky.callback(upd,ctx)
            render.assert_called_once_with(user,"es")
            gift,change=q.edit_message_media.await_args.kwargs["reply_markup"].inline_keyboard
            self.assertEqual(gift[0].text,"🎁")
            self.assertEqual(gift[0].url,"https://t.me/fixture_bot?startapp="+entry)
            msg.photo=[True]
            q.data=change[0].callback_data
            await lucky.callback(upd,ctx)
            q.delete_message.assert_awaited_once()
            bot.send_message.assert_awaited_once_with(chat_id=user.id,text=prompt,reply_markup=keyboard)
            intro_once.consume(user.id,entry)
            await user_handlers.cmd_start(upd,ctx)
            reply.assert_awaited_with(prompt,reply_markup=keyboard)
            self.assertFalse(intro_once.pending(user.id,entry))
            self.assertTrue(intro_once.editable(user.id,entry))
            self.assertFalse(welcome.show_gift_video(user.id,entry,1900000000))
            self.assertEqual(intro_once.preference(user.id),"es")
            chat.type="group"
            await user_handlers.cmd_start(upd,ctx)
            self.assertEqual(reply.await_count,2)

    async def test_private_recovery(self):
        with tempfile.TemporaryDirectory() as d,patch.object(intro_once,"DB",Path(d)/"db"), \
             patch.object(lucky.database,"get_user",AsyncMock(return_value=None)):
            reply=AsyncMock()
            upd=SimpleNamespace(effective_chat=SimpleNamespace(type="private"),effective_user=SimpleNamespace(id=888,language_code="es"),
                                message=SimpleNamespace(reply_text=reply))
            member=SimpleNamespace(status="left")
            ctx=SimpleNamespace(bot=SimpleNamespace(username="fixture_bot",get_chat_member=AsyncMock(return_value=member)))
            await lucky.private_start(upd,ctx)
            self.assertIsNone(intro_once.channel_entry(888))
            member.status="member"
            await lucky.private_start(upd,ctx)
            entry=intro_once.channel_entry(888)
            self.assertTrue(entry.startswith("welcome_"))
            self.assertIn(entry,reply.await_args.kwargs["reply_markup"].inline_keyboard[0][0].callback_data)
            intro_once.consume(888,entry)
            await lucky.private_start(upd,ctx)
            self.assertTrue(reply.await_args.kwargs["reply_markup"].inline_keyboard[0][0].url.endswith("startapp=home"))

    async def test_one_use_and_consent(self):
        with patch.object(welcome.trials,"expiry",AsyncMock(return_value=0)),patch.object(welcome,"Bot"),patch.object(welcome.trials,"prepare",AsyncMock(return_value=(1900000000,[("General","https://t.me/test")]))) as prepare:
            async def call(path):
                return await welcome.action(101,"test","/welcome/"+path,b"test","test")
            data=await call("offer")
            prepare.assert_not_called()
            for route in ("claim/no","claim/AR/es/"+data["ticket"],"video/US/es"):
                with self.assertRaises(ValueError):
                    await call(route)
            prepare.assert_not_called()
            path="claim/"+data["ticket"]
            self.assertEqual((await call(path))["link"],"https://t.me/test")
            with self.assertRaises(ValueError):
                await call(path)
            prepare.assert_awaited_once()
            welcome.trials.expiry.return_value=1
            self.assertTrue((await call("offer"))["used"])

    async def test_private_link(self):
        with tempfile.TemporaryDirectory() as d, patch.object(intro_once,"DB",Path(d)/"db"), \
             patch.object(welcome,"DB",intro_once.DB),patch.object(lucky.trials,"TEST",101), \
             patch("config.ADMIN_CHAT_ID",999),patch.object(lucky.database,"get_user",AsyncMock(return_value=None)):
            with intro_once.connection() as db:
                db.execute("CREATE TABLE trials (uid INTEGER,expires INTEGER)")
            user=SimpleNamespace(id=101,language_code="en")
            ctx=SimpleNamespace(bot=SimpleNamespace(username="testbot"))
            self.assertIsNone(intro_once.channel_entry(101))
            text,kb=await lucky.welcome_entry(user,ctx,joined=True)
            data=kb.inline_keyboard[0][0].callback_data
            self.assertTrue(data.startswith("lg:intro:welcome_"))
            entry=data.split(":")[2]
            self.assertFalse(intro_once.pending(102,entry))
            self.assertFalse(welcome.describe(101,"home","es","en","PE")["launch"])
            self.assertEqual(welcome.describe(101,entry,"en","en","PE")["language"],"es")
            self.assertEqual(welcome.describe(101,entry,"en","pt-BR",None)["language"],"pt-BR")
            self.assertFalse(intro_once.choose(102,entry,"de"))
            self.assertTrue(intro_once.choose(101,entry,"ja"))
            self.assertEqual(welcome.describe(101,entry,"en","pt-BR","PE")["language"],"ja")
            self.assertTrue(set(welcome.IP_LANG.values())<=set(welcome.VIDEOS))
            async def call(route):
                return await welcome.action(101,entry,"/welcome/"+route,b"test","test","PE")
            self.assertEqual(len((await call("video"))["sources"]),23)
            await call("seen")
            await call("language/fr")
            self.assertTrue(welcome.describe(101,entry,"es","en","PE")["launch"])
            with intro_once.connection() as db:
                db.execute("INSERT INTO trials VALUES(101,1900000000)")
            state=welcome.describe(101,entry,"es","en","PE")
            self.assertFalse(state["launch"])
            self.assertEqual(state["language"],"fr")
            self.assertEqual(state["end"],1900000000)
            for op in ["video","language/xx"]:
                with self.assertRaises(ValueError):
                    await call(op)
            with patch.object(lucky,"outside_community",AsyncMock(return_value=True)):
                _,again=await lucky.welcome_entry(user,ctx,joined=True)
            self.assertTrue(again.inline_keyboard[0][0].callback_data.endswith(":fr"))
            self.assertFalse(welcome.describe(101,entry,"es","en","PE")["launch"])
            intro_once.arm_test()
            self.assertIsNone(intro_once.channel_entry(101))
            second=intro_once.channel_entry(101,True)
            self.assertNotEqual(second,entry)
            self.assertTrue(intro_once.pending(101,second))
            self.assertFalse(welcome.describe(101,second,"fr","fr","PE")["launch"])
            intro_once.consume(101,second)
            self.assertIsNone(intro_once.channel_entry(101,True))

