import unittest
from telegram import WebAppInfo
from handlers.user_handlers import build_welcome_menu
from handlers import lucky
from utils.buttons import inline_button
from types import SimpleNamespace


class NativeStyles(unittest.TestCase):
    def test_types_and_callback_payloads(self):
        for data, style in [
            ("live_cancel_12","danger"), ("live_placed_12","success"),
            ("lg:claim:PE:es:example","success"), ("live_pay","primary"),
            ("lg:langs:welcome_example:0",None), ("lg:free",None),
            ("menu_principal",None), ("noop",None),
        ]:
            button=inline_button("Label",callback_data=data).to_dict()
            self.assertEqual(button.get("style"),style)
            self.assertEqual(button["callback_data"],data)
        app=inline_button("Open",web_app=WebAppInfo(url="https://example.org")).to_dict()
        self.assertEqual(app["style"],"success")
        self.assertEqual(app["web_app"]["url"],"https://example.org")
        self.assertNotIn("style",inline_button("Link",url="https://example.org").to_dict())

    def test_main_menu(self):
        for bank in (True,False):
            kb=build_welcome_menu(bank,"es",True,"https://t.me/example").to_dict()["inline_keyboard"]
            self.assertEqual([item.get("style") for item in kb[1]],["primary","success"])
            self.assertEqual(kb[2][0].get("style"),None if bank else "primary")

    def test_pages_all_locales(self):
        for lang in lucky.VIDEOS:
            for page in range(3):
                prompt,board=lucky.intro_languages(SimpleNamespace(language_code=lang),"welcome_example",page)
                self.assertEqual(prompt,"Choose your language · Elige tu idioma\n"
                                        "请选择语言 · اختر لغتك · Choisissez votre langue")
                keys=board.to_dict()["inline_keyboard"]
                options=[b for row in keys[:-1] for b in row]
                self.assertTrue(all(b["style"]=="primary" for b in options))
                self.assertTrue(all(b["text"]==lucky.VIDEOS[b["callback_data"].split(":")[-1]][1]
                                    for b in options))
                if page==0:
                    self.assertTrue(options[0]["callback_data"].endswith(":"+lang))
                self.assertTrue(all(b.get("style")=="danger" for b in keys[-1]))
                self.assertEqual([b["text"] for b in keys[-1]],[
                    str(i+1)+(" ●" if i==page else "") for i in range(3)])
                self.assertEqual([b["callback_data"] for b in keys[-1]],
                                 [f"lg:langs:welcome_example:{i}" for i in range(3)])
                saved_prompt,saved=lucky.intro_languages(SimpleNamespace(language_code="en"),"welcome_example",page,lang)
                self.assertEqual(saved_prompt,prompt)
                rows=saved.to_dict()["inline_keyboard"]
                self.assertEqual(rows[-1],keys[-1])
                self.assertTrue(all(b["style"]=="primary" for row in rows[:-1] for b in row))
                self.assertTrue(all(b["text"]==lucky.VIDEOS[b["callback_data"].split(":")[-1]][1]
                                    for row in rows[:-1] for b in row))
                self.assertFalse(any("✓" in b["text"] for row in rows[:-1] for b in row))
