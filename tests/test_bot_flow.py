"""Runs real Telegram updates through the bot with a fake Telegram connection."""

import asyncio
import datetime
import importlib

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import AnswerCallbackQuery, GetMe, SendMessage
from aiogram.types import CallbackQuery, Chat, Message, Update, User

GRANDMA = User(id=111, is_bot=False, first_name="Grandma")
DAUGHTER = User(id=222, is_bot=False, first_name="Aigerim")
BOT_USER = User(id=999, is_bot=True, first_name="Sakta", username="SaktaTestBot")


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.sent = []  # (chat_id, text, reply_markup)

    async def make_request(self, bot, method, timeout=None):
        if isinstance(method, GetMe):
            return BOT_USER
        if isinstance(method, SendMessage):
            self.sent.append((method.chat_id, method.text, method.reply_markup))
            return Message(message_id=len(self.sent), date=datetime.datetime.now(),
                           chat=Chat(id=method.chat_id, type="private"), text=method.text)
        if isinstance(method, AnswerCallbackQuery):
            self.sent.append(("popup", method.text, None))
            return True
        raise AssertionError(f"unexpected call {type(method).__name__}")

    async def close(self):
        pass

    async def stream_content(self, *a, **k):
        raise NotImplementedError


def msg(user, text, n=[0]):
    n[0] += 1
    return Update(update_id=n[0], message=Message(
        message_id=n[0], date=datetime.datetime.now(), chat=Chat(id=user.id, type="private"),
        from_user=user, text=text))


def button(user, data, n=[1000]):
    n[0] += 1
    return Update(update_id=n[0], callback_query=CallbackQuery(
        id=str(n[0]), from_user=user, chat_instance="x", data=data,
        message=Message(message_id=1, date=datetime.datetime.now(),
                        chat=Chat(id=user.id, type="private"), text="x")))


def test_full_demo_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "bot.db"))
    import storage
    importlib.reload(storage)
    import bot as sakta
    importlib.reload(sakta)

    session = FakeSession()
    tg = Bot("123456:" + "A" * 35, session=session)

    async def run():
        feed = lambda u: sakta.dp.feed_update(tg, u)
        await feed(msg(GRANDMA, "/start"))
        await feed(button(GRANDMA, "lang:ru"))
        await feed(msg(GRANDMA, "/family"))
        link = session.sent[-1][1].split("\n")[-1]
        assert link == "https://t.me/SaktaTestBot?start=fam_111"

        await feed(msg(DAUGHTER, "/start fam_111"))
        assert any(c == 111 and "Aigerim" in t for c, t, _ in session.sent)

        session.sent.clear()
        await feed(msg(GRANDMA, "Национальный банк: ваша карта заблокирована. "
                                "Срочно переведите деньги на безопасный счёт."))
        to_grandma = [t for c, t, _ in session.sent if c == 111]
        to_daughter = [t for c, t, _ in session.sent if c == 222]
        assert to_grandma[-1].startswith("ОПАСНО")
        assert "предупредили вашу семью" in to_grandma[-1]
        assert to_daughter and to_daughter[0].startswith("ВНИМАНИЕ: Grandma")
        assert "безопасный счёт" not in to_daughter[0]  # message text never sent to family

        markup = session.sent[-1][2] if session.sent[-1][0] == 111 else None
        report_data = [b.callback_data for row in markup.inline_keyboard for b in row][-1]
        await feed(button(GRANDMA, report_data))
        assert session.sent[-1][0] == "popup" and "Спасибо" in session.sent[-1][1]

    asyncio.run(run())
    conn = storage.connect()
    assert conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0] == 1
    assert conn.execute("SELECT risk FROM checks").fetchone()[0] == "danger"
