"""Sakta Telegram bot: checks scam messages, screenshots, links and numbers,
warns the user and alerts their family.

Run:  python bot.py   (needs BOT_TOKEN in .env)
"""

import asyncio
import io
import logging
import os
from collections import OrderedDict

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, User
from dotenv import load_dotenv

load_dotenv()

import ai  # noqa: E402
import checker  # noqa: E402  (after load_dotenv so env vars are set)
import storage  # noqa: E402
from texts import t  # noqa: E402

# Logs never contain message text.
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("sakta")

dp = Dispatcher()
db = storage.connect()

# Recent checked texts, kept in memory only so the "This is a scam" button can save them.
# Nothing is written to disk unless the user presses the button.
RECENT: "OrderedDict[int, tuple[str, str]]" = OrderedDict()
RECENT_MAX = 500


def remember(check_id: int, text: str, scam_type: str) -> None:
    RECENT[check_id] = (text, scam_type)
    while len(RECENT) > RECENT_MAX:
        RECENT.popitem(last=False)


def lang_of(user: User) -> str:
    return storage.get_lang(db, user.id)


def lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Кыргызча", callback_data="lang:ky"),
        InlineKeyboardButton(text="Русский", callback_data="lang:ru"),
        InlineKeyboardButton(text="English", callback_data="lang:en"),
    ]])


def result_keyboard(check_id: int, risk: str, lang: str) -> InlineKeyboardMarkup:
    row = [InlineKeyboardButton(text=t("btn_report", lang), callback_data=f"rep:{check_id}")]
    if risk != "danger":  # danger already alerts the family automatically
        row.insert(0, InlineKeyboardButton(text=t("btn_alert", lang), callback_data="alert"))
    return InlineKeyboardMarkup(inline_keyboard=[row])


async def alert_family(bot: Bot, user: User, reason: str | None) -> int:
    """Send an alert to every linked family member. Never includes the message itself."""
    sent = 0
    for guardian_id in storage.guardians(db, user.id):
        g_lang = storage.get_lang(db, guardian_id)
        text = (t("family_alert", g_lang, name=user.first_name, reason=reason) if reason
                else t("family_alert_manual", g_lang, name=user.first_name))
        try:
            await bot.send_message(guardian_id, text)
            sent += 1
        except Exception as e:  # guardian blocked the bot, etc.
            log.warning("family alert failed: %s", type(e).__name__)
    return sent


async def reply_with_result(m: Message, bot: Bot, res: dict, input_kind: str) -> None:
    user = m.from_user
    lang = lang_of(user)
    check_id = storage.save_check(db, res["risk"], res["type"], input_kind, res["source"])
    remember(check_id, res.get("text", ""), res["type"])
    log.info("check %s: %s %s via %s", check_id, res["risk"], res["type"], res["source"])

    reply = t(res["risk"], lang, reason=res["reason"])
    if res["risk"] == "danger" and await alert_family(bot, user, res["reason"]):
        reply += "\n\n" + t("family_warned", lang)
    await m.answer(reply, reply_markup=result_keyboard(check_id, res["risk"], lang))


async def run_check(m: Message, bot: Bot, text: str, input_kind: str) -> None:
    lang = lang_of(m.from_user)
    try:
        res = await checker.check(text, m.from_user.id, lang, db)
    except Exception as e:
        log.exception("check failed: %s", type(e).__name__)
        await m.answer(t("error", lang))
        return
    await reply_with_result(m, bot, res, input_kind)


# ---------- commands ----------

@dp.message(CommandStart())
async def on_start(m: Message, command: CommandObject, bot: Bot):
    storage.touch_user(db, m.from_user.id)
    args = command.args or ""

    if args.startswith("fam_"):
        try:
            user_id = int(args[4:])
        except ValueError:
            user_id = 0
        lang = lang_of(m.from_user)
        if not user_id or not storage.link_family(db, user_id, m.from_user.id):
            await m.answer(t("family_self", lang))
            return
        await m.answer(t("family_linked_guardian", lang))
        try:
            await bot.send_message(user_id, t("family_linked_user", storage.get_lang(db, user_id),
                                              name=m.from_user.first_name))
        except Exception as e:
            log.warning("could not notify user: %s", type(e).__name__)
        return

    await m.answer(t("choose_lang", "ru"), reply_markup=lang_keyboard())


@dp.message(Command("lang"))
async def on_lang(m: Message):
    await m.answer(t("choose_lang", "ru"), reply_markup=lang_keyboard())


@dp.message(Command("help"))
async def on_help(m: Message):
    await m.answer(t("help", lang_of(m.from_user)))


@dp.message(Command("family"))
async def on_family(m: Message, bot: Bot):
    storage.touch_user(db, m.from_user.id)
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=fam_{m.from_user.id}"
    await m.answer(t("family_invite", lang_of(m.from_user), link=link))


# ---------- inputs ----------

@dp.message(F.photo | (F.document & F.document.mime_type.startswith("image/")))
async def on_image(m: Message, bot: Bot):
    storage.touch_user(db, m.from_user.id)
    lang = lang_of(m.from_user)
    await m.answer(t("reading_screenshot", lang))
    if m.photo:
        file, media_type = m.photo[-1], "image/jpeg"
    else:
        file, media_type = m.document, m.document.mime_type
    buf = await bot.download(file, destination=io.BytesIO())
    try:
        res = await checker.check_image(buf.getvalue(), media_type, m.caption or "", m.from_user.id, lang, db)
    except Exception as e:
        log.exception("screenshot check failed: %s", type(e).__name__)
        await m.answer(t("error", lang))
        return
    if res is None:
        await m.answer(t("ocr_failed", lang))
        return
    await reply_with_result(m, bot, res, "screenshot")


@dp.message(F.voice | F.audio | F.video_note)
async def on_voice(m: Message):
    await m.answer(t("voice_not_supported", lang_of(m.from_user)))


@dp.message(F.text & ~F.text.startswith("/"))
async def on_text(m: Message, bot: Bot):
    storage.touch_user(db, m.from_user.id)
    await m.answer(t("checking", lang_of(m.from_user)))
    kind = "link" if checker.find_links(m.text) else "number" if storage.find_numbers(m.text) else "text"
    await run_check(m, bot, m.text, kind)


# ---------- buttons ----------

@dp.callback_query(F.data.startswith("lang:"))
async def on_lang_button(c: CallbackQuery):
    lang = c.data.split(":", 1)[1]
    storage.set_lang(db, c.from_user.id, lang)
    await c.message.answer(t("lang_set", lang) + "\n\n" + t("start", lang))
    await c.answer()


@dp.callback_query(F.data == "alert")
async def on_alert_button(c: CallbackQuery, bot: Bot):
    lang = lang_of(c.from_user)
    sent = await alert_family(bot, c.from_user, None)
    await c.answer(t("family_alerted", lang) if sent else t("no_family", lang), show_alert=not sent)


@dp.callback_query(F.data.startswith("rep:"))
async def on_report_button(c: CallbackQuery):
    lang = lang_of(c.from_user)
    item = RECENT.pop(int(c.data.split(":", 1)[1]), None)
    if item is None:
        await c.answer(t("report_expired", lang), show_alert=True)
        return
    text, scam_type = item
    storage.save_report(db, text, scam_type)
    await c.answer(t("report_thanks", lang), show_alert=True)


async def main() -> None:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN is missing. Copy .env.example to .env and add the token from @BotFather.")
    bot = Bot(token)
    mode = "FAKE_API" if os.getenv("FAKE_API") == "1" else f"Claude ({ai.MODEL}) + rules" if ai.available() else "rules only (no ANTHROPIC_API_KEY)"
    log.info("Sakta started, checks via %s", mode)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
