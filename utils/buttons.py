"""Consistent native Telegram button styles, independent of translated labels."""
from urllib.parse import urlsplit
from telegram import InlineKeyboardButton


def button_style(callback_data=None, url=None, web_app=None):
    action = callback_data if isinstance(callback_data, str) else ""
    if action.startswith("live_cancel_"):
        return "danger"
    if web_app or (url and urlsplit(url).hostname in {"t.me", "telegram.me"}):
        return "success"
    if action.startswith(("lg:claim:", "lg:community:", "live_placed_")) or action in {
        "menu_admin_resultado", "menu_admin_nuevo_pick",
    }:
        return "success"
    if action in {"noop", "menu_principal", "menu_luckyboy_no_link", "lg:free",
                  "menu_mi_banca", "menu_ayuda", "menu_admin_stats", "settings_change_country"}:
        return None
    if action.startswith(("lg:intro:", "lg:v:", "set_lang_")):
        return "primary"
    if action.startswith(("lg:c:", "lg:back:", "group_pick_bookmakers_")):
        return None
    if action.startswith(("menu_", "settings_", "group_pick_", "live_", "sb_",
                          "lg:p:", "lg:r:", "lg:stars:")):
        return "primary"
    return None


def inline_button(text, *, style=None, **kwargs):
    # python-telegram-bot 21.9 forwards newer Bot API fields via api_kwargs.
    style = style or button_style(kwargs.get("callback_data"), kwargs.get("url"), kwargs.get("web_app"))
    if style:
        kwargs["api_kwargs"] = {"style": style, **(kwargs.get("api_kwargs") or {})}
    return InlineKeyboardButton(text, **kwargs)
