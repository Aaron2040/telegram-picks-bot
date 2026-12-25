import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace
from handlers.registries import panel,show,LABELS
from utils.lucky import VIDEOS, PREFERRED
from urllib.parse import urlsplit


class Registries(unittest.IsolatedAsyncioTestCase):
    def test_localization(self):
        self.assertEqual(set(LABELS), set(VIDEOS))
        for lang in VIDEOS:
            for code in PREFERRED:
                _,buttons=panel(dict(country=code,language=lang))
                if buttons:
                    button=buttons.inline_keyboard[0][0]
                    self.assertEqual(button.text,LABELS[lang])
                    self.assertEqual(urlsplit(button.url).scheme,"https")
        self.assertIsNone(panel({})[1])

    async def test_private_only(self):
        update=SimpleNamespace(effective_chat=SimpleNamespace(type="channel"),
            effective_user=SimpleNamespace(id=1),effective_message=AsyncMock())
        with patch("handlers.registries.database.get_user",AsyncMock(return_value={"country":"PE","language":"es"})) as get:
            await show(update,None)
            get.assert_not_called()
            update.effective_chat.type="private"
            await show(update,None)
            update.effective_message.reply_text.assert_awaited_once()

