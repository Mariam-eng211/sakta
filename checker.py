"""Talks to Brain's check API, with a local backup so the demo never dies.

API contract (agreed with Brain):
    POST {API_URL}/check
    request:  {"text": "...", "lang": "ru" | "ky", "user_id": "<hashed id>"}
    response: {"risk": "danger" | "unsure", "reason": "one sentence", "type": "fake_bank"}

Modes:
    FAKE_API=1    -> always "danger" (for building the bot before the API exists)
    API_URL set   -> ask Brain's API; if it fails or is slow, use local rules
    API_URL empty -> local rules only

Rule: the result is never "safe". Only "danger" or "unsure".
"""

import hashlib
import os
import re
from difflib import SequenceMatcher
from urllib.parse import urlparse

import httpx

import storage
from texts import reason

API_TIMEOUT = float(os.getenv("API_TIMEOUT", "8"))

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


def hashed_user(user_id: int) -> str:
    return hashlib.sha256(f"sakta-{user_id}".encode()).hexdigest()[:16]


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

    if strong or len(found) >= 2:
        return {"risk": "danger", "reason": reason(found[0], lang),
                "type": TYPE_FOR_SIGNAL[found[0]], "source": "local"}
    if found:
        return {"risk": "unsure", "reason": reason(found[0], lang),
                "type": TYPE_FOR_SIGNAL[found[0]], "source": "local"}

    # A bare phone number that nobody reported.
    if numbers and len(re.sub(r"[\d\s+\-()]", "", text)) == 0:
        return {"risk": "unsure", "reason": reason("unknown_number", lang), "type": "other", "source": "local"}
    return {"risk": "unsure", "reason": reason("nothing_found", lang), "type": "other", "source": "local"}


def _clean(result: dict, lang: str) -> dict:
    """Make sure an API answer follows our rules: only danger or unsure, always a reason."""
    risk = result.get("risk")
    if risk not in ("danger", "unsure"):
        risk = "unsure"
    return {
        "risk": risk,
        "reason": result.get("reason") or reason("nothing_found", lang),
        "type": result.get("type") or "other",
        "source": result.get("source", "api"),
    }


async def check(text: str, user_id: int, lang: str = "ru", conn=None) -> dict:
    if os.getenv("FAKE_API") == "1":
        return {"risk": "danger", "reason": reason("safe_account", lang), "type": "fake_bank", "source": "fake"}

    local = local_check(text, lang, conn)
    api_url = os.getenv("API_URL", "").rstrip("/")
    if not api_url:
        return local

    try:
        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
            r = await client.post(f"{api_url}/check",
                                  json={"text": text, "lang": lang, "user_id": hashed_user(user_id)})
            r.raise_for_status()
            result = _clean(r.json(), lang)
    except Exception:
        return local

    # A strong local signal (reported number, fake link, safe account) always wins.
    if local["risk"] == "danger" and result["risk"] != "danger":
        return local
    return result
