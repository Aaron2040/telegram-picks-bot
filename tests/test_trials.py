import asyncio
import unittest
import time
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock,patch
import database
from handlers import trials,lucky


class Trial(unittest.IsolatedAsyncioTestCase):
    async def test_departure_signals_panel_even_without_trial(self):
        chat=next(iter(trials.CHATS))
        user=NS(id=123,is_bot=False)
        event=NS(chat=NS(id=chat),old_chat_member=NS(status="member"),new_chat_member=NS(user=user,status="left"))
        await trials.membership(NS(chat_member=event),self.ctx)
        self.assertEqual(await trials.one("SELECT revision FROM community_changes WHERE uid=123"),(1,))
        self.assertEqual(await trials.expiry(123),0)

    async def test_one_gateway_and_five_expirations(self):
        from datetime import datetime,timezone
        self.bot.get_chat_member.side_effect=lambda c,u:NS(status="left" if c in trials.CHATS else "member")
        self.bot.create_chat_invite_link.return_value=NS(invite_link="https://t.me/+general")
        text,kb=await lucky.trial_menu(self.ctx,123,"PE","es")
        self.assertIn("7 días",text)
        token=self.ctx.user_data["offer"][-1]
        _,kb=await lucky.trial_menu(self.ctx,123,"PE","es",token)
        self.assertEqual([b.url for row in kb.inline_keyboard for b in row if b.url],["https://t.me/+general"])
        self.bot.create_chat_invite_link.assert_awaited_once()
        self.assertEqual(self.bot.create_chat_invite_link.call_args.kwargs["chat_id"],next(iter(trials.CHATS)))
        end=await trials.expiry(123)
        for chat in trials.CHATS:
            user=NS(id=123,is_bot=False)
            event=NS(chat=NS(id=chat),from_user=user,old_chat_member=NS(status="left"),
                     new_chat_member=NS(user=user,status="member"),date=datetime.now(timezone.utc),invite_link=None)
            await trials.membership(NS(chat_member=event),self.ctx)
        await trials.prepare(self.bot,123)
        self.assertEqual(await trials.expiry(123),end)
        self.bot.get_chat_member.side_effect=None
        await trials.write("UPDATE trials SET expires=1")
        await trials.expire(self.bot)
        self.assertEqual({c.kwargs["chat_id"] for c in self.bot.unban_chat_member.await_args_list},set(trials.CHATS))
        self.assertEqual((await trials.prepare(self.bot,123))[1],[])

    async def asyncSetUp(self):
        self.saved=database._global_db,database.DB_PATH
        database._global_db=None
        database.DB_PATH=":memory:"
        await database.init_db()
        await trials.init()
        self.chats=patch.object(trials,"CHATS",{-1001111111111-i:("General" if not i else str(i)) for i in range(5)})
        self.chats.start()
        self.bot=NS(id=999,get_chat_member=AsyncMock(return_value=NS(status="member")),
                    unban_chat_member=AsyncMock(),create_chat_invite_link=AsyncMock())
        self.ctx=NS(bot=self.bot,user_data={},bot_data={})
    async def asyncTearDown(self):
        await database._global_db.close()
        database._global_db,database.DB_PATH=self.saved
        self.chats.stop()

    async def test_confirm(self):
        text,kb=await lucky.trial_menu(self.ctx,42,"PE","es")
        self.assertIn("Una sola prueba por cuenta",text)
        self.assertEqual(await trials.expiry(42),0)
        await lucky.trial_menu(self.ctx,42,"PE","es","invalid")
        self.assertEqual(await trials.expiry(42),0)
        token=self.ctx.user_data["offer"][-1]
        end_text,kb=await lucky.trial_menu(self.ctx,42,"PE","es",token)
        self.assertIn("(Lima)",end_text)
        self.assertIn("📌 Condiciones",end_text)
        self.assertIn("Una sola prueba por cuenta",end_text)
        self.assertIn("Acceso hasta",end_text)
        self.assertIn("Salir y volver no reinicia",end_text)
        self.assertEqual(len(kb.inline_keyboard),3)
        self.assertEqual(kb.inline_keyboard[0][0].text,"Unirme a la comunidad")
        self.assertEqual(sum(bool(b.url) for row in kb.inline_keyboard for b in row),1)
        self.assertNotIn("Telegram Stars",str(kb))
        self.bot.create_chat_invite_link.assert_not_awaited()
        end=await trials.expiry(42)
        await lucky.trial_menu(self.ctx,42,"PE","es")
        self.assertEqual(end,await trials.expiry(42))
        self.assertEqual(await trials.one("SELECT COUNT(*) FROM trial_chats WHERE managed=1"),(0,))

    async def test_once(self):
        ends=await asyncio.gather(trials.claim(12,100),trials.claim(12,101))
        self.assertEqual(ends,[100+trials.WEEK]*2)
        self.assertEqual(await trials.claim(12,2000000),ends[0])
        self.assertEqual(await trials.claim(13,2000000),2000000+trials.WEEK)
        self.assertIn("Ya usaste",(await lucky.trial_menu(self.ctx,12,"PE","es"))[0])
        with patch.object(trials,"TEST",77):
            await trials.claim(77,10)
            self.assertEqual(await trials.claim(77,2000000),2000000+trials.WEEK)

    async def test_access(self):
        chat=next(iter(trials.CHATS))
        self.bot.get_chat_member.side_effect=lambda c,u:NS(status="left" if c==chat else "member")
        link=NS(invite_link="https://t.me/+example")
        self.bot.create_chat_invite_link.return_value=link
        end,links=await trials.prepare(self.bot,42)
        self.assertTrue(self.bot.create_chat_invite_link.call_args.kwargs["creates_join_request"])
        await trials.prepare(self.bot,42)
        self.bot.create_chat_invite_link.assert_awaited_once()
        req=NS(chat=NS(id=chat),from_user=NS(id=43),invite_link=link,approve=AsyncMock(),decline=AsyncMock())
        await trials.request(NS(chat_join_request=req),self.ctx)
        req.decline.assert_awaited_once()
        req.from_user.id=42
        self.bot._post=AsyncMock()
        trials.remember_card(self.ctx,42,33)
        await trials.request(NS(chat_join_request=req),self.ctx)
        req.approve.assert_awaited_once()
        self.bot._post.assert_awaited_once_with("deleteEphemeralMessage",
             dict(chat_id=trials.GENERAL_CHANNEL_ID,receiver_user_id=42,ephemeral_message_id=33))
        await trials.expire(self.bot)
        self.bot.unban_chat_member.assert_not_awaited()
        await trials.write("UPDATE trials SET expires=1")
        self.bot.get_chat_member.side_effect=None
        await trials.expire(self.bot)
        await trials.expire(self.bot)
        self.bot.unban_chat_member.assert_awaited_once_with(chat_id=chat,user_id=42,only_if_banned=False)

