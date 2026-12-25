"""Decides DANGER or NOT SURE for a message or screenshot.

Layers:
    1. Claude (ai.py): reads the message or screenshot, names the trick, explains it
    2. Link check: lookalike bank and government domains, suspicious domain endings
    3. Reported-number database: numbers users reported as scams
    4. Rules: patterns from official warnings, in Kyrgyz and Russian

How they combine:
    - A strong signal (reported number, fake link, "safe account", request for a code)
      always means DANGER, whatever the AI says.
    - Otherwise the AI decides. Without an API key, or if the AI fails, the rules decide.
    - FAKE_API=1 always answers DANGER (only for building and testing the bot).

Rule: the result is never "safe". Only "danger" or "unsure".
"""

import asyncio
import os
import re
from difflib import SequenceMatcher
from urllib.parse import urlparse

import ai
import ocr
import storage
from texts import reason

# Real domains that scammers copy. Brain: check and extend this list.
OFFICIAL_DOMAINS = [
    "nbkr.kg", "mbank.kg", "optimabank.kg", "demirbank.kg", "bakai.kg",
    "rsk.kg", "kicb.net", "aiylbank.kg", "gov.kg", "tunduk.kg",
]
BRAND_WORDS = ["nbkr", "mbank", "optimabank", "demirbank", "bakai", "kicb", "aiylbank", "tunduk", "gknb"]
SUSPICIOUS_TLDS = {"top", "xyz", "click", "icu", "online", "site", "live", "buzz", "shop", "cfd", "sbs", "rest"}

URL_RE = re.compile(r"(?:https?://)?(?:www\.)?([a-z0-9\-]+(?:\.[a-z0-9\-]+)+)(?:/\S*)?", re.I)

# (signal, strong?, patterns). Strong signal alone = danger. Two weak signals = danger.
SIGNALS = [
    ("safe_account", True, [
        r"безопасн\w*\s+сч[её]т", r"защищ[её]нн\w*\s+сч[её]т", r"резервн\w*\s+сч[её]т",
        r"коопсуз\s+эсеп", r"корголгон\s+эсеп", r"резервдик\s+эсеп",
    ]),
    ("code_request", True, [
        r"код\w*\s+из\s+смс", r"(назовите|сообщите|продиктуйте|скажите)\s+код", r"cvv", r"cvc",
        r"смс[\s\-]*код", r"sms[\s\-]*код", r"кодду\s+(айт|жөнөт)", r"коддон", r"кодду\s+бериңиз",
    ]),
    ("fake_authority", False, [
        r"гкнб", r"укмк", r"нацбанк", r"национальн\w*\s+банк", r"улуттук\s+банк",
        r"служб\w*\s+безопасности", r"милици\w*", r"полици\w*", r"следовател\w*", r"прокуратур\w*",
    ]),
    ("card_blocked", False, [
        r"карт\w*\s+(была\s+)?заблокирован\w*", r"блокировк\w*\s+карт", r"карта\w*\s+бөгөттөл\w*",
        r"подозрительн\w*\s+операци\w*", r"шектүү\s+операция",
    ]),
    ("fake_loan", False, [
        r"кредит\w*\s+одобрен", r"займ\w*\s+без", r"без\s+проверк\w*\s+кредит", r"одобрен\w*\s+займ",
        r"насыя\w*\s+(берил|жактыр)", r"микрокредит",
    ]),
    ("prize", False, [
        r"вы\s+выиграли", r"ваш\s+приз", r"получите\s+подарок", r"розыгрыш", r"утуп\s+алдыңыз", r"байге",
    ]),
    ("relative", False, [
        r"мама,?\s+я", r"попал\w*\s+в\s+(беду|дтп|аварию)", r"это\s+я,?\s+нов\w*\s+номер",
        r"апа,?\s+мен", r"жаңы\s+номерим",
    ]),
    ("urgency", False, [
        r"срочно", r"немедленно", r"за\s+\d+\s+минут", r"в\s+течение\s+\d+\s+(минут|час)", r"прямо\s+сейчас",
        r"тез\s+арада", r"шашылыш", r"дароо",
    ]),
]

TYPE_FOR_SIGNAL = {
    "safe_account": "fake_bank", "code_request": "fake_bank", "card_blocked": "fake_bank",
    "fake_authority": "fake_authority", "fake_loan": "fake_loan", "prize": "prize",
    "relative": "relative", "bad_link": "phishing_link", "reported_number": "reported_number",
    "urgency": "other",
}


# ---------- link check ----------

def _registered_domain(host: str) -> str:
    parts = host.lower().split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host.lower()


def link_is_suspicious(url: str) -> bool:
    host = urlparse(url if "://" in url else "http://" + url).hostname or ""
    host = host.lower().removeprefix("www.")
    if not host or "." not in host:
        return False
    reg = _registered_domain(host)
    if reg in OFFICIAL_DOMAINS or host in OFFICIAL_DOMAINS:
        return False
    tld = host.rsplit(".", 1)[-1]
    name = reg.split(".")[0]
    # Brand word inside a domain that is not the official one: mbank-kg.top, nbkr.kg.verify.xyz
    if any(word in host for word in BRAND_WORDS):
        return True
    # Lookalike: mbamk.kg, optimabenk.kg
    for official in OFFICIAL_DOMAINS:
        official_name = official.split(".")[0]
        if len(official_name) >= 4 and SequenceMatcher(None, name, official_name).ratio() >= 0.8:
            return True
    return tld in SUSPICIOUS_TLDS


def find_links(text: str) -> list[str]:
    links = []
    for m in URL_RE.finditer(text):
        host = m.group(1)
        tld = host.rsplit(".", 1)[-1]
        if tld.isalpha() and len(tld) >= 2:
            links.append(m.group(0))
    return links


# ---------- local backup checker ----------

def local_check(text: str, lang: str = "ru", conn=None) -> dict:
    low = text.lower()
    found: list[str] = []
    strong = False

    for signal, is_strong, patterns in SIGNALS:
        if any(re.search(p, low) for p in patterns):
            found.append(signal)
            strong = strong or is_strong

    if any(link_is_suspicious(link) for link in find_links(text)):
        found.insert(0, "bad_link")
        strong = True

    numbers = storage.find_numbers(text)
    if conn is not None and any(storage.is_reported_number(conn, n) for n in numbers):
        found.insert(0, "reported_number")
        strong = True

    # Order reasons so the most useful one is shown first.
    priority = ["reported_number", "bad_link", "safe_account", "code_request", "relative",
                "fake_loan", "prize", "card_blocked", "fake_authority", "urgency"]
    found.sort(key=priority.index)

    base = {"signals": found, "strong": strong, "source": "rules"}
    if strong or len(found) >= 2:
        return {**base, "risk": "danger", "reason": reason(found[0], lang), "type": TYPE_FOR_SIGNAL[found[0]]}
    if found:
        return {**base, "risk": "unsure", "reason": reason(found[0], lang), "type": TYPE_FOR_SIGNAL[found[0]]}

    # A bare phone number that nobody reported.
    if numbers and len(re.sub(r"[\d\s+\-()]", "", text)) == 0:
        return {**base, "risk": "unsure", "reason": reason("unknown_number", lang), "type": "other"}
    return {**base, "risk": "unsure", "reason": reason("nothing_found", lang), "type": "other"}


def combine(rules: dict, ai_result: dict | None) -> dict:
    """Merge the rules and the AI into one answer."""
    if ai_result is None or not ai_result.get("reason"):
        return rules
    if rules["strong"] and ai_result["risk"] != "danger":
        return {**rules, "source": "rules"}  # a strong rule hit is never overruled
    result = {**ai_result, "signals": rules["signals"], "strong": rules["strong"]}
    if rules["strong"]:
        result["source"] = "ai+rules"
    return result


def _fake(lang: str) -> dict:
    return {"risk": "danger", "reason": reason("safe_account", lang), "type": "fake_bank",
            "source": "fake", "signals": [], "strong": False}


async def _ai_safe(coro):
    try:
        return await coro
    except Exception as e:  # network, rate limit, auth: fall back to rules
        ai.log.warning("AI check failed, using rules: %s", type(e).__name__)
        return None


async def check(text: str, user_id: int = 0, lang: str = "ru", conn=None, use_ai: bool = True) -> dict:
    """Check a text message, link or phone number."""
    if os.getenv("FAKE_API") == "1":
        return _fake(lang)
    rules = local_check(text, lang, conn)
    ai_result = await _ai_safe(ai.analyze_text(text, lang)) if use_ai and ai.available() else None
    return {**combine(rules, ai_result), "text": text}


async def check_image(data: bytes, media_type: str = "image/jpeg", caption: str = "", user_id: int = 0,
                      lang: str = "ru", conn=None) -> dict | None:
    """Check a screenshot. Claude reads it directly; Tesseract OCR is the backup.

    Returns None when no text could be read at all.
    """
    if os.getenv("FAKE_API") == "1":
        return _fake(lang)
    ai_result = await _ai_safe(ai.analyze_image(data, media_type, caption, lang)) if ai.available() else None
    if ai_result and ai_result.get("text"):
        text = f"{caption} {ai_result['text']}".strip()
    else:
        try:
            text = f"{caption} {await asyncio.to_thread(ocr.image_to_text, data)}".strip()
        except Exception:
            text = caption
    if ai_result is None and len(text) < 10:
        return None
    rules = local_check(text, lang, conn)
    if ai_result is None and ai.available():
        ai_result = await _ai_safe(ai.analyze_text(text, lang))
    return {**combine(rules, ai_result), "text": text}
