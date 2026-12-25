import json
import unittest
import tempfile
from pathlib import Path
from utils import intro_once
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from telegram import Update
from telegram.ext import ExtBot
from telegram.request import BaseRequest
from handlers import lucky
from utils.lucky import directory

class Wire(BaseRequest):
    async def initialize(self): pass
    async def shutdown(self): pass
    async def do_request(self,url,method,request_data=None,**kwargs):
        name = url.split("/")[-1]
        data = request_data.parameters
        if name in ("sendMessage","editEphemeralMessageText","editEphemeralMessageReplyMarkup") and "reply_markup" in data:
            self.last_keyboard=json.loads(request_data.json_parameters["reply_markup"])["inline_keyboard"]
        self.calls.append((name,data))
        result = True
        if name=="getMe":
            result = dict(id=1234,first_name="Test",is_bot=True,username="fixture_bot")
        if name in ("sendMessage","sendVideo","sendPhoto"):
            if data["chat_id"]==self.chat["id"]:
                result = dict(message_id=0,ephemeral_message_id=getattr(self,"notice_id",11),date=1770000000,chat=self.chat)
            else:
                result = dict(message_id=22,date=1770000000,chat=dict(id=data["chat_id"],type="private"))
            if name=="sendVideo":
                result["video"] = dict(file_id="file",file_unique_id="id",width=320,height=180,duration=111)
            if name=="sendPhoto":
                if self.gift=="reject":
                    return 400,b'{"ok":false,"error_code":400,"description":"Bad Request: invalid icon"}'
                result["reply_markup"]=json.loads(request_data.json_parameters["reply_markup"])
                if self.gift=="strip":
                    result["reply_markup"]["inline_keyboard"][0][0].pop("icon_custom_emoji_id")
        return 200,json.dumps(dict(ok=True,result=result)).encode()

class Welcome(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.w = Wire()
        self.w.calls = []
        self.w.chat = dict(id=lucky.GENERAL_CHANNEL_ID,type="channel",title="LuckyGuy")
        self.user = dict(id=456,first_name="Demo",is_bot=False)
        self.bot=ExtBot("1234:local",request=self.w)
        await self.bot.initialize()
        self.ctx=SimpleNamespace(bot=self.bot,user_data={},bot_data={"lucky_ready":True})
        self.w.calls.clear()

    async def asyncTearDown(self):
        await self.bot.shutdown()

    async def click(self,data,video=False,photo=False,private=False,mid=None):
        msg=dict(chat=self.w.chat,message_id=0,date=1770000000,ephemeral_message_id=mid or 11,text="demo")
        if private:
            msg=dict(chat=dict(id=self.user["id"],type="private"),message_id=mid or 21,date=1770000000)
        if photo:
            msg.pop("text",None)
            msg["photo"]=[dict(file_id="card",file_unique_id="card",width=1200,height=500)]
        if video: msg["video"]=dict(file_id="test",file_unique_id="test",width=320,height=180,duration=111)
        obj={"id":"test","from":self.user,"message":msg,"chat_instance":"test","data":"lg:"+data}
        await lucky.callback(Update.de_json(dict(update_id=1,callback_query=obj),self.bot),self.ctx)

    async def test_scope(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(intro_once,"DB",Path(tmp)/"test.db"))
        self.enterContext(patch.object(lucky.database,"get_user",AsyncMock(return_value=None)))
        for change in [dict(type="supergroup"),dict(id=-12345),{}]:
            event={"from":self.user,"chat":dict(self.w.chat,**change),"date":1770000000,
                   "old_chat_member":dict(user=self.user,status="left"),"new_chat_member":dict(user=self.user,status="member")}
            await lucky.joined(Update.de_json(dict(update_id=2,chat_member=event),self.bot),self.ctx)
        self.assertEqual(len(self.w.calls),1)
        name,d=self.w.calls[0]
        self.assertEqual(name,"sendMessage")
        self.assertTrue(all(b["style"]=="primary" for row in self.w.last_keyboard[:-1] for b in row))
        self.assertEqual([b["style"] for b in self.w.last_keyboard[-1]],["danger"]*3)
        data=d["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
        self.assertTrue(data.startswith("lg:intro:welcome_"))
        entry=data.split(":")[2]
        self.assertEqual(d["ephemeral_message_parameters"],{"receiver_user_id":456})
        await lucky.joined(Update.de_json(dict(update_id=3,chat_member=event),self.bot),self.ctx)
        self.assertEqual(len(self.w.calls),2)
        self.assertEqual(self.w.calls[-1][1]["reply_markup"],d["reply_markup"])
        await self.click("langs:"+entry+":1")
        self.assertEqual(self.w.calls[-1][0],"editEphemeralMessageText")
        self.assertEqual([b["style"] for b in self.w.last_keyboard[-1]],["danger"]*3)
        await self.click("intro:"+entry+":es")
        action,photo=self.w.calls[-1]
        self.assertEqual(action,"editEphemeralMessageMedia")
        self.assertEqual(photo["receiver_user_id"],456)
        self.assertEqual(photo["media"]["type"],"photo")
        btn=photo["reply_markup"]["inline_keyboard"][0][0]
        self.assertEqual(btn["url"],"https://t.me/fixture_bot?startapp="+entry)
        self.assertEqual((btn["text"],btn["style"]),("🎁","danger"))
        self.assertEqual(intro_once.choice(456,entry),"es")
        intro_once.consume(456,entry)
        count=len(self.w.calls)
        with patch.object(lucky,"outside_community",AsyncMock(return_value=False)):
            await lucky.joined(Update.de_json(dict(update_id=4,chat_member=event),self.bot),self.ctx)
        self.assertEqual(len(self.w.calls),count)
        with patch.object(lucky,"outside_community",AsyncMock(return_value=True)):
            await lucky.joined(Update.de_json(dict(update_id=5,chat_member=event),self.bot),self.ctx)
        self.assertEqual(len(self.w.calls),count+1)
        action,menu=self.w.calls[-1]
        self.assertEqual(action,"sendMessage")
        self.assertEqual(menu["ephemeral_message_parameters"],{"receiver_user_id":456})
        item=menu["reply_markup"]["inline_keyboard"][0][0]
        self.assertEqual(item["style"],"primary")
        self.assertEqual(item["text"],"Español")
        await self.click("intro:"+entry+":en")
        self.assertEqual(self.w.calls[-1][0],"editEphemeralMessageMedia")
        self.assertFalse(intro_once.pending(456,entry))
        self.assertEqual(intro_once.preference(456),"en")
        await self.click("free")
        self.assertEqual(self.w.calls[-1][0],"deleteEphemeralMessage")

    async def test_channel_gift(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(intro_once,"DB",Path(tmp)/"test.db"))
        self.enterContext(patch.object(lucky.trials,"TEST",456))
        self.enterContext(patch.object(lucky.intro_card,"render",return_value=b"image"))
        entry=intro_once.channel_entry(456,True)
        for outcome in ("strip","reject","accept"):
            with self.subTest(outcome=outcome):
                self.ctx.bot_data={"lucky_ready":True}
                self.w.calls.clear()
                self.w.gift=outcome
                self.w.notice_id=12
                await self.click("intro:"+entry+":es")
                op,card=self.w.calls[1]
                self.assertEqual(op,"sendPhoto")
                self.assertEqual(card["ephemeral_message_parameters"],
                                 {"receiver_user_id":456,"callback_query_id":"test"})
                gift=card["reply_markup"]["inline_keyboard"][0][0]
                self.assertEqual((gift["icon_custom_emoji_id"],gift["text"],gift["style"]),
                                 (lucky.GIFT_ICON,"🎁","danger"))
                self.assertEqual(bool(self.ctx.bot_data.get("channel_gift")),outcome=="accept")
                op,data=self.w.calls[-1]
                if outcome=="accept":
                    self.assertEqual(op,"editEphemeralMessageReplyMarkup")
                    self.assertEqual(data["ephemeral_message_id"],12)
                    button=data["reply_markup"]["inline_keyboard"][0][0]
                    self.assertEqual(button["icon_custom_emoji_id"],lucky.GIFT_ICON)
                    self.assertEqual(button["url"],gift["url"])
                    self.assertNotIn("🎁",button["text"])
                    await self.click("intro:"+entry+":en",mid=12)
                    self.assertEqual(self.w.calls[-1][1]["reply_markup"]["inline_keyboard"][0][0],button)
                elif outcome=="strip":
                    self.assertEqual(op,"deleteEphemeralMessage")
                    self.assertEqual(data["ephemeral_message_id"],11)
                else:
                    self.assertEqual(op,"editEphemeralMessageMedia")
                    self.assertNotIn("icon_custom_emoji_id",data["reply_markup"]["inline_keyboard"][0][0])

    async def test_returning_membership(self):
        chats={-1:"General",-2:"Giveaways",-3:"Big Odds",-4:"Ladder Challenges",-5:"Live Bets"}
        statuses=dict.fromkeys(chats,"left")
        async def lookup(chat,uid,**kwargs):
            return SimpleNamespace(status=statuses[chat])
        bot=SimpleNamespace(get_chat_member=lookup)
        with patch.object(lucky.trials,"CHATS",chats):
            self.assertTrue(await lucky.outside_community(bot,456))
            for chat in chats:
                statuses[chat]="member"
                self.assertFalse(await lucky.outside_community(bot,456))
                statuses[chat]="left"
            bot.get_chat_member=AsyncMock(side_effect=lucky.TelegramError("timeout"))
            self.assertFalse(await lucky.outside_community(bot,456))

    async def test_correct_language_on_card(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(intro_once,"DB",Path(tmp)/"test.db"))
        entry=intro_once.channel_entry(456,True)
        await self.click("intro:"+entry+":es")
        card=self.w.calls[-1][1]["reply_markup"]["inline_keyboard"]
        self.assertEqual([row[0]["style"] for row in card],["danger","primary"])
        self.assertEqual(card[0][0]["text"],"🎁")
        self.assertEqual(card[1][0]["text"],"⇄ Cambiar idioma")
        self.w.notice_id=12
        with patch.object(lucky.intro_card,"render") as render:
            await self.click(card[1][0]["callback_data"].removeprefix("lg:"),photo=True)
            self.assertEqual([op for op,_ in self.w.calls[-2:]],["sendMessage","deleteEphemeralMessage"])
            picker,old=[args for _,args in self.w.calls[-2:]]
            self.assertEqual(picker["ephemeral_message_parameters"],{"receiver_user_id":456,"callback_query_id":"test"})
            self.assertIn("Elige tu idioma",picker["text"])
            self.assertEqual((old["receiver_user_id"],old["ephemeral_message_id"]),(456,11))
            await self.click("langs:"+entry+":1",mid=12)
            self.assertEqual(self.w.calls[-1][0],"editEphemeralMessageText")
            self.assertEqual(self.w.calls[-1][1]["ephemeral_message_id"],12)
            render.assert_not_called()
        await self.click("intro:"+entry+":fr",mid=12)
        op,updated=self.w.calls[-1]
        self.assertEqual(op,"editEphemeralMessageMedia")
        buttons=updated["reply_markup"]["inline_keyboard"]
        self.assertEqual([row[0]["style"] for row in buttons],["danger","primary"])
        self.assertEqual(buttons[0][0]["url"],card[0][0]["url"])
        self.assertEqual(buttons[0][0]["text"],"🎁")
        self.assertEqual(buttons[1][0]["text"],"⇄ Changer de langue")
        self.assertEqual(intro_once.choice(456,entry),"fr")
        self.assertEqual(intro_once.preference(456),"fr")
        intro_once.consume(456,entry)
        await self.click("langs:"+entry+":0",photo=True,private=True)
        self.assertEqual([op for op,_ in self.w.calls[-2:]],["sendMessage","deleteMessage"])
        self.assertEqual(self.w.calls[-2][1]["chat_id"],456)
        self.assertIn("Elige tu idioma",self.w.calls[-2][1]["text"])
        self.assertEqual(self.w.calls[-1][1]["message_id"],21)
        await self.click("intro:"+entry+":en",private=True,mid=22)
        self.assertEqual(self.w.calls[-1][0],"editMessageMedia")
        self.assertEqual(intro_once.preference(456),"en")
        self.assertFalse(intro_once.pending(456,entry))
        self.assertFalse(intro_once.editable(999,entry))
        self.assertFalse(intro_once.editable(456,entry+"x"))
        self.assertEqual([op for op,_ in self.w.calls if op.startswith("send")],["sendMessage"]*2)

    async def test_catalog(self):
        langs=[]
        for i in range(3):
            prompt,kb=lucky.intro_languages(SimpleNamespace(language_code="en"),"welcome_"+"a"*24,i)
            self.assertNotIn("residencia",prompt)
            for row in kb.inline_keyboard:
                for option in row:
                    self.assertLessEqual(len(option.callback_data.encode()),64)
                    if option.callback_data.startswith("lg:intro:"):
                        langs.append(option.callback_data.split(":")[-1])
        self.assertCountEqual(langs,lucky.VIDEOS)
        self.assertEqual(set(langs),set(lucky.intro_card.OPEN))
        self.assertEqual(set(langs),set(lucky.intro_card.CHANGE))
        self.assertEqual(lucky.intro_card.display_name(SimpleNamespace(first_name="Aarón")),"Aarón")
        self.assertEqual(lucky.intro_card.display_name(SimpleNamespace(username="demo")),"@demo")

        display=lucky.intro_card.display_name
        self.assertEqual(display(SimpleNamespace(first_name="R",last_name="C",username=None)),"RC")
        self.assertEqual(display(SimpleNamespace(first_name="  Ana ",last_name="María  Pérez")),"Ana María Pérez")
        self.assertEqual(display(SimpleNamespace(first_name="R",last_name="C",username="demo")),"@demo")
        self.assertEqual(display(SimpleNamespace(first_name="RC",last_name=None)),"RC")
        for page in range(3):
            prompt, keyboard = lucky.country_page(page)
            for phrase in ("Select your country of residence", "Selecciona tu país de residencia",
                           "请选择您的居住国家或地区", "اختر بلد إقامتك", "Sélectionnez votre pays de résidence"):
                self.assertEqual(prompt.count(phrase),1)
            self.assertTrue(keyboard.inline_keyboard[0][0].callback_data.startswith("lg:c:"))
        self.assertEqual(set(lucky.ORDER),set(lucky.PREFERRED))
        self.assertEqual(len(lucky.ORDER),len(set(lucky.ORDER)))
        for region,locale in lucky.PREFERRED.items():
            rows=lucky.language_page(region)[1].inline_keyboard
            keys=[b.callback_data.split(":")[-1] for row in rows for b in row if b.callback_data.startswith("lg:v:")]
            self.assertEqual(keys[0],locale)
            self.assertEqual(len(keys),23)
            self.assertEqual(set(keys),set(lucky.VIDEOS))
        for key in lucky.VIDEOS:
            path=lucky.video_path(key)
            for p in (path,path.parent/"intro"/path.name):
                self.assertTrue(10000<p.stat().st_size<50000000)
        self.assertFalse(directory("OTHER"))
        self.assertFalse(directory("CA"))
        await self.click("c:PE")
        self.assertEqual(self.w.calls[-1][0],"editEphemeralMessageText")
        self.assertEqual(self.w.calls[-1][1]["receiver_user_id"],456)

    async def test_repeated_language_taps(self):
        import asyncio
        started,release=asyncio.Event(),asyncio.Event()
        async def slow(*args):
            started.set()
            await release.wait()
        with patch.object(lucky,"handle_selection",AsyncMock(side_effect=slow)) as handle:
            first=asyncio.create_task(self.click("v:PE:es",video=True))
            await asyncio.wait_for(started.wait(),2)
            await asyncio.gather(*(self.click("v:PE:es",video=True) for _ in range(5)))
            release.set()
            await first
            self.assertEqual(handle.await_count,1)
            await self.click("v:PE:en",video=True)
            self.assertEqual(handle.await_count,2)
        for action in ("r:PE:es","p:0:es"):
            await self.click(action,video=True)
            self.assertEqual([n for n,d in self.w.calls[-2:]],["sendMessage","deleteEphemeralMessage"])
            self.assertNotIn("video",self.w.calls[-2][1])
            self.assertEqual(self.w.calls[-2][1]["ephemeral_message_parameters"]["receiver_user_id"],456)
        self.assertFalse(any(n=="sendVideo" for n,d in self.w.calls))

    async def test_video(self):
        with patch.object(lucky.database,"register_user",AsyncMock()), patch.object(lucky.database,"update_user_preferences",AsyncMock()) as save:
            for region in ("PE","IN"):
                await self.click("v:"+region+":es")
                self.assertEqual(save.call_args.args[1:3],(region,"es"))
                name,data=self.w.calls[-1]
                self.assertEqual(name,"editEphemeralMessageMedia")
                self.assertEqual(data["receiver_user_id"],456)
                self.assertNotIn("MINCETUR",str(data["reply_markup"]))
            count=save.call_count
            await self.click("v:PE:missing")
            await self.click("v:ZZ:es")
            self.assertEqual(count,save.call_count)

    async def test_localized_success_and_retry(self):
        from telegram.error import BadRequest
        self.assertEqual(set(lucky.TEXT),set(lucky.VIDEOS))
        with patch.object(lucky.database,"register_user",AsyncMock()), patch.object(lucky.database,"update_user_preferences",AsyncMock()), patch.object(lucky,"deliver",AsyncMock()) as send:
            for key, (_,name,welcome,join,free,empty) in lucky.VIDEOS.items():
                self.assertEqual(set(lucky.NAMES[key]),set(lucky.REGIONS))
                self.assertIn(lucky.TEXT[key][0],lucky.country_page(0,key)[0])
                self.assertIn(lucky.TEXT[key][1],lucky.language_page("PE",key)[0])
                send.side_effect = None
                await self.click("v:PE:"+key)
                _,dest,path,caption,kb,_ = send.call_args.args
                self.assertEqual(path,lucky.video_path(key))
                self.assertEqual(caption,f"👋 {welcome} · LuckyGuy\n🇵🇪 {lucky.NAMES[key]['PE']} · {name}")
                self.assertEqual(kb.inline_keyboard[0][0].text,lucky.TRY[key])
                self.assertEqual(kb.inline_keyboard[1][0].text,free)
                send.side_effect = BadRequest("test")
                with self.assertLogs("handlers.lucky",level="WARNING"):
                    await self.click("v:PE:"+key)
                self.assertEqual(self.w.calls[-1][1]["text"],"⚠️ 🎬 "+name+" · "+lucky.TEXT[key][2])


    @patch.object(lucky.trials,"expiry",AsyncMock(return_value=0))
    async def test_preview(self):
        for key in lucky.VIDEOS:
            for action in ("community","back"):
                await self.click(action+":PE:"+key,video=True)
                name,d=self.w.calls[-1]
                self.assertEqual(name,"editEphemeralMessageCaption")
                self.assertEqual(d["receiver_user_id"],456)
                self.assertEqual("Telegram Stars" in str(d["reply_markup"]),action=="community")
                self.assertNotIn("MINCETUR",str(d))
                self.assertNotIn("https://",str(d))
            await self.click("stars:"+key,video=True)
            name,d=self.w.calls[-1]
            self.assertEqual(name,"answerCallbackQuery")
            self.assertEqual(d["text"],lucky.COMMUNITY[key][2])
        self.assertFalse(any("invoice" in n.lower() for n,d in self.w.calls))

    async def test_trial_replaces_video(self):
        self.assertEqual(lucky.video_menu("PE","es")[1].inline_keyboard[0][0].text,"Probar 7 días gratis")
        with patch.object(lucky.trials,"expiry",AsyncMock(return_value=0)):
            await self.click("community:PE:es",video=True)
            self.assertIn("Una sola prueba por cuenta",self.w.calls[-1][1]["caption"])
            token=self.ctx.user_data["offer"][-1]
            with patch.object(lucky.trials,"prepare",AsyncMock(return_value=(2000000000,[("General","https://t.me/+demo")]))):
                await self.click("claim:PE:es:"+token,video=True)
        self.assertEqual([n for n,d in self.w.calls[-2:]],["sendMessage","deleteEphemeralMessage"])
        self.assertEqual(self.w.calls[-2][1]["ephemeral_message_parameters"]["receiver_user_id"],456)
        self.assertIn(456,self.ctx.bot_data["trial_cards"])
