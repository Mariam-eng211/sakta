import asyncio

import pytest

import checker
import storage

SCAMS = [
    ("ru", "Ваша карта заблокирована. Для защиты средств срочно переведите деньги на безопасный счёт."),
    ("ru", "Здравствуйте, это служба безопасности банка. Назовите код из СМС для отмены операции."),
    ("ru", "Вам звонит следователь ГКНБ. Срочно сообщите, есть ли у вас кредиты."),
    ("ru", "Кредит одобрен! Займ без проверок, деньги срочно на карту, только сегодня."),
    ("ru", "Подтвердите данные карты: http://mbank-kg.top/verify"),
    ("ru", "Мама, я попал в беду, срочно переведи 20000 на этот номер"),
    ("ky", "Картаңыз бөгөттөлдү. Акчаңызды коопсуз эсепке которуңуз."),
    ("ky", "Сиз утуп алдыңыз! Байгени алуу үчүн тез арада төлөңүз."),
    ("ru", "Ваш аккаунт будет удалён, войдите: optimabenk.kg/login"),
]
NORMAL = [
    ("ru", "Привет, ты сегодня придёшь на ужин?"),
    ("ru", "Скидка 20% на все товары в нашем магазине до воскресенья."),
    ("ky", "Эртең саат бешке чейин үйгө кел."),
    ("ru", "Вот ссылка на урок: https://www.youtube.com/watch?v=abc"),
]


@pytest.mark.parametrize("lang,text", SCAMS)
def test_scams_are_danger(lang, text):
    res = checker.local_check(text, lang)
    assert res["risk"] == "danger", res


@pytest.mark.parametrize("lang,text", NORMAL)
def test_normal_messages_are_not_danger(lang, text):
    res = checker.local_check(text, lang)
    assert res["risk"] == "unsure", res


@pytest.mark.parametrize("lang,text", SCAMS + NORMAL)
def test_never_safe(lang, text):
    res = checker.local_check(text, lang)
    assert res["risk"] in ("danger", "unsure")
    assert "безопасно" not in res["reason"].lower()
    assert res["reason"]


def test_reasons_follow_language():
    ru = checker.local_check(SCAMS[0][1], "ru")["reason"]
    ky = checker.local_check(SCAMS[0][1], "ky")["reason"]
    assert ru != ky


def test_official_links_not_flagged():
    for url in ["https://mbank.kg", "nbkr.kg/ru/news", "https://www.optimabank.kg/cards"]:
        assert not checker.link_is_suspicious(url), url


def test_fake_links_flagged():
    for url in ["http://mbank-kg.top", "nbkr.kg.secure-login.xyz", "mbamk.kg", "bakai-bonus.online"]:
        assert checker.link_is_suspicious(url), url


def test_reported_number_becomes_danger(tmp_path):
    conn = storage.connect(str(tmp_path / "t.db"))
    assert checker.local_check("0555 12 34 56", "ru", conn)["risk"] == "unsure"
    storage.save_report(conn, "Звоните на +996 555 123 456 срочно", "fake_bank")
    res = checker.local_check("0555 12 34 56", "ru", conn)
    assert res["risk"] == "danger"
    assert res["type"] == "reported_number"


def test_fake_api_mode(monkeypatch):
    monkeypatch.setenv("FAKE_API", "1")
    res = asyncio.run(checker.check("привет", 1, "ru"))
    assert res["risk"] == "danger" and res["source"] == "fake"


def test_api_down_falls_back_to_local(monkeypatch):
    monkeypatch.setenv("API_URL", "http://127.0.0.1:9")  # nothing listens here
    res = asyncio.run(checker.check(SCAMS[0][1], 1, "ru"))
    assert res["risk"] == "danger" and res["source"] == "local"


def test_api_safe_answer_is_downgraded():
    assert checker._clean({"risk": "safe", "reason": "ok"}, "ru")["risk"] == "unsure"
