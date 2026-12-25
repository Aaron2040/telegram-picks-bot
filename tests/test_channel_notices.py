import unittest
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, patch
from telegram.error import TimedOut
from telegram.ext import ApplicationHandlerStop
from handlers import channel_notices as notices


class Notices(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.object(notices,"ADMIN_CHAT_ID",70))
        self.enterContext(patch.object(notices,"GENERAL_CHANNEL_ID",-10099))
        self.enterContext(patch.object(notices.trials,"CHATS",{-1:"General"}))
        self.calls=[]
        async def record(**kw):
            self.calls.append(kw)
            return Obj(message_id=len(self.calls),link="https://t.me/c/99/1")
        self.bot=Obj(id=50,send_photo=AsyncMock(side_effect=record),send_message=AsyncMock(side_effect=record),
            get_chat=AsyncMock(return_value=Obj(id=-10099,type="channel",title="LuckyGuy")),
            get_chat_member=AsyncMock(return_value=Obj(status="administrator",can_post_messages=True)))
        self.ctx=Obj(user_data={},bot=self.bot)
        self.up=Obj(effective_user=Obj(id=70,is_bot=False),effective_chat=Obj(id=70,type="private"),
                    message=Obj(reply_text=AsyncMock()))

    def button(self,action):
        draft=self.ctx.user_data[notices.KEY]
        return Obj(data=f"notice:{draft.token}:{action}",message=Obj(message_id=draft.message_id),
                   answer=AsyncMock(),edit_message_reply_markup=AsyncMock())

    async def tap(self,action):
        self.up.callback_query=self.button(action) if isinstance(action,str) else action
        await notices.callback(self.up,self.ctx)

    async def receive(self,body=None,photo=None):
        self.up.message=Obj(text=body,caption=body,photo=[Obj(file_id=photo)] if photo else [])
        with self.assertRaises(ApplicationHandlerStop):
            await notices.receive(self.up,self.ctx)

    async def draft(self):
        await notices.start(self.up,self.ctx)
        await self.tap("pre")
        await self.receive(notices.EXAMPLE,"idA")

    async def test_demo_private_only(self):
        await notices.simulate(self.up,self.ctx)
        self.assertTrue(notices.SAMPLE.is_file())
        self.assertIn("SIMULACIÓN",self.calls[0]["caption"])
        self.assertEqual(self.calls[0]["chat_id"],70)
        self.assertNotIn("reply_markup",self.calls[0])
        self.assertFalse(self.ctx.user_data)

    async def test_edit_preview_and_exact_single_post(self):
        await self.draft()
        stale=self.button("post")
        await self.tap("edit")
        await self.receive("A & B vs C\nLiga · 18:00\n<selección>\n2.10\nNota")
        await self.tap("photo")
        await self.receive(photo="idB")
        preview=self.calls[-1]
        self.assertIn("&lt;selección&gt;",preview["caption"])
        self.assertIn("2,10",preview["caption"])
        await self.tap(stale)
        self.assertTrue(all(r["chat_id"]==70 for r in self.calls))
        button=self.button("post")
        await self.tap(button)
        await self.tap(button)
        self.assertEqual([r for r in self.calls if r["chat_id"]!=70],
            [dict(chat_id=-10099,photo="idB",caption=preview["caption"],parse_mode="HTML")])
        self.assertNotIn(notices.KEY,self.ctx.user_data)

    async def test_live_validation_and_cancel(self):
        await notices.start(self.up,self.ctx)
        await self.tap("live")
        await self.receive(photo="live-image")
        for bad in ["", "a\nb\nc\nNaN","a\nb\nc\n1","a\nb\nc\n1,9\n"+"😀"*600]:
            await self.receive(bad)
            self.assertEqual(self.ctx.user_data[notices.KEY].step,"data")
        await self.receive("A vs B\nLiga · 12′ 0-0\nEjemplo\n1.85")
        self.assertIn("EN VIVO",self.calls[-1]["caption"])
        post=self.button("post")
        await self.tap("cancel")
        await self.tap(post)
        self.assertTrue(all(r["chat_id"]==70 for r in self.calls))

    async def test_wrong_sender_or_destination(self):
        await self.draft()
        post=self.button("post")
        self.up.effective_user.id=71
        await self.tap(post)
        await notices.start(self.up,self.ctx)
        self.up.effective_user.id=70
        self.up.effective_chat.type="channel"
        await self.tap(post)
        self.bot.get_chat.assert_not_awaited()
        self.up.effective_chat.type="private"
        self.bot.get_chat.return_value.title="General"
        await self.tap(post)
        self.bot.get_chat.return_value.title="LuckyGuy"
        self.bot.get_chat_member.return_value.can_post_messages=False
        await self.tap(post)
        self.assertTrue(all(r["chat_id"]==70 for r in self.calls))

    async def test_timeout_never_repeats(self):
        await self.draft()
        self.bot.send_photo.reset_mock()
        self.bot.send_photo.side_effect=TimedOut()
        post=self.button("post")
        await self.tap(post)
        await self.tap(post)
        self.bot.send_photo.assert_awaited_once()
        self.assertIn("Revisa LuckyGuy",self.calls[-1]["text"])
