"""Tests for the AI layer with a fake Claude client (no API calls, no cost)."""

import asyncio
import json
from types import SimpleNamespace

import pytest

import ai
import checker


class FakeMessages:
    def __init__(self, answer=None, stop_reason="end_turn", error=None, raw=None):
        self.answer, self.stop_reason, self.error, self.raw = answer, stop_reason, error, raw
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        text = self.raw if self.raw is not None else json.dumps(self.answer)
        return SimpleNamespace(stop_reason=self.stop_reason, content=[SimpleNamespace(type="text", text=text)])


@pytest.fixture
def fake_claude(monkeypatch):
    def install(**kwargs):
        messages = FakeMessages(**kwargs)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        monkeypatch.setattr(ai, "_client", SimpleNamespace(beta=SimpleNamespace(messages=messages)))
        return messages
    return install


def answer(risk="danger", scam_type="fake_authority", reason="AI reason", text=""):
    return {"risk": risk, "scam_type": scam_type, "tricks": ["urgency"], "reason": reason, "message_text": text}


# A scam with no keywords from the rules: the AI must catch it.
TRICKY = "Здравствуйте, это Айбек из отдела проверки. По вашему делу нужно внести залог до вечера, иначе будут проблемы."


def test_ai_catches_scam_rules_miss(fake_claude):
    fake_claude(answer=answer())
    assert checker.local_check(TRICKY, "ru")["risk"] == "unsure"
    res = asyncio.run(checker.check(TRICKY, 1, "ru"))
    assert res["risk"] == "danger" and res["source"] == "ai" and res["reason"] == "AI reason"


def test_strong_rule_is_never_overruled(fake_claude):
    fake_claude(answer=answer(risk="unsure", scam_type="other", reason="Looks fine"))
    res = asyncio.run(checker.check("Переведите деньги на безопасный счёт", 1, "ru"))
    assert res["risk"] == "danger" and res["source"] == "rules"


def test_ai_unsure_wins_over_two_weak_rules(fake_claude):
    fake_claude(answer=answer(risk="unsure", scam_type="other", reason="News article"))
    res = asyncio.run(checker.check("Нацбанк срочно повысил ставку, пишут новости", 1, "ru"))
    assert res["risk"] == "unsure" and res["source"] == "ai"


def test_ai_error_falls_back_to_rules(fake_claude):
    fake_claude(error=RuntimeError("network down"))
    res = asyncio.run(checker.check("Переведите деньги на безопасный счёт", 1, "ru"))
    assert res["risk"] == "danger" and res["source"] == "rules"


@pytest.mark.parametrize("kwargs", [
    {"answer": answer(), "stop_reason": "refusal"},
    {"answer": answer(), "stop_reason": "schema_enforcement_failed"},
    {"raw": "not json"},
])
def test_unusable_ai_answers_fall_back(fake_claude, kwargs):
    fake_claude(**kwargs)
    res = asyncio.run(checker.check(TRICKY, 1, "ru"))
    assert res["source"] == "rules"


def test_ai_cannot_say_safe(fake_claude):
    fake_claude(answer=answer(risk="safe", reason="It is fine"))
    res = asyncio.run(checker.check("Привет, как дела?", 1, "ru"))
    assert res["risk"] == "unsure"


def test_request_shape(fake_claude):
    messages = fake_claude(answer=answer())
    asyncio.run(checker.check(TRICKY, 1, "ky"))
    call = messages.calls[0]
    assert call["model"] == ai.MODEL
    assert call["output_config"]["format"]["schema"] == ai.RESULT_SCHEMA
    assert "Kyrgyz" in call["system"] and "{lang}" not in call["system"]
    assert "<message>" in call["messages"][0]["content"][0]["text"]
    assert call["fallbacks"] == "default"


def test_screenshot_uses_ai_vision(fake_claude):
    messages = fake_claude(answer=answer(text="Ваша карта заблокирована, назовите код из СМС"))
    res = asyncio.run(checker.check_image(b"fake-png-bytes", "image/png", "", 1, "ru"))
    assert res["risk"] == "danger" and "код" in res["text"]
    assert messages.calls[0]["messages"][0]["content"][0]["type"] == "image"
    assert "code_request" in res["signals"]  # rules also ran on the text Claude read


def test_no_key_means_rules_only(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    res = asyncio.run(checker.check(TRICKY, 1, "ru"))
    assert res["source"] == "rules"
