"""Sakta web demo: paste a message or upload a screenshot, see what Sakta says.

Run locally:  streamlit run streamlit_app.py
Deploy:       Streamlit Community Cloud, main file streamlit_app.py,
              secret ANTHROPIC_API_KEY (and optional BOT_USERNAME).
"""

import asyncio
import os

import streamlit as st

# Streamlit Cloud keeps keys in st.secrets; the AI layer reads them from the environment.
for key in ("ANTHROPIC_API_KEY", "BOT_USERNAME", "CLAUDE_MODEL"):
    try:
        if key in st.secrets and not os.getenv(key):
            os.environ[key] = st.secrets[key]
    except Exception:  # no secrets file locally
        pass

import ai  # noqa: E402
import checker  # noqa: E402
from texts import t  # noqa: E402

MAX_CHECKS_PER_SESSION = 30
MAX_CHARS = 2000

EXAMPLES = [
    {
        "label": "Fake National Bank",
        "text": "Национальный банк КР: ваша карта заблокирована из-за подозрительной операции. "
                "Для защиты средств срочно переведите деньги на безопасный счёт.",
        "english": "National Bank: your card is blocked because of a suspicious operation. "
                   "To protect your money, urgently move it to a safe account.",
    },
    {
        "label": "No-keyword scam",
        "text": "Здравствуйте, это Айбек из отдела проверки. По вашему делу нужно внести залог до вечера, "
                "иначе будут проблемы. Никому не говорите, это конфиденциально.",
        "english": "Hello, this is Aibek from the inspection department. You must pay a deposit on your case "
                   "by tonight, or there will be problems. Tell no one, this is confidential.",
    },
    {
        "label": "Fake prize (Kyrgyz)",
        "text": "Куттуктайбыз! Сиз утуп алдыңыз! Байгени алуу үчүн тез арада 500 сом төлөңүз.",
        "english": "Congratulations! You won! Pay 500 som right away to get your prize.",
    },
    {
        "label": "Normal message",
        "text": "Привет! Завтра в 5 встречаемся у школы?",
        "english": "Hi! Are we meeting at the school tomorrow at 5?",
    },
]

LAYER_NAMES = {
    "ai": "Claude AI",
    "ai+rules": "Claude AI + safety rules",
    "rules": "Safety rules",
    "fake": "Test mode",
}
SIGNAL_NAMES = {
    "safe_account": "'safe account' request", "code_request": "asks for a code", "bad_link": "fake link",
    "reported_number": "reported number", "fake_authority": "fake authority", "urgency": "urgency",
    "card_blocked": "'card blocked'", "fake_loan": "fake loan", "prize": "prize", "relative": "fake relative",
}

st.set_page_config(page_title="Sakta: AI scam checker", page_icon=None, layout="centered")
st.session_state.setdefault("checks", 0)
st.session_state.setdefault("text", "")

st.title("Sakta")
st.markdown("**AI scam checker for families in Kyrgyzstan.** Paste a suspicious message or upload a screenshot. "
            "Sakta answers **DANGER** or **NOT SURE**, and explains the trick. It never says \"safe\".")

bot = os.getenv("BOT_USERNAME")
if bot:
    st.markdown(f"Full version with family alerts: Telegram bot [@{bot}](https://t.me/{bot})")
if not ai.available():
    st.info("Running without the AI layer (no API key set): only the safety rules are active.")

lang = st.radio("Answer language", ["en", "ru", "ky"], horizontal=True,
                format_func={"en": "English", "ru": "Русский", "ky": "Кыргызча"}.get)

st.caption("Try an example:")
cols = st.columns(len(EXAMPLES))
for col, ex in zip(cols, EXAMPLES):
    if col.button(ex["label"], width="stretch"):
        st.session_state.text = ex["text"]
        st.session_state.english = ex["english"]

text = st.text_area("Message, link or phone number", key="text", height=130, max_chars=MAX_CHARS)
if st.session_state.get("english") and text and any(text == ex["text"] for ex in EXAMPLES):
    st.caption("English translation: " + st.session_state.english)
image = st.file_uploader("...or a screenshot", type=["png", "jpg", "jpeg", "webp"])

if st.button("Check with Sakta", type="primary", width="stretch"):
    if st.session_state.checks >= MAX_CHECKS_PER_SESSION:
        st.warning("Demo limit reached for this session. Refresh the page later to try again.")
        st.stop()
    if not text.strip() and image is None:
        st.warning("Paste a message or upload a screenshot first.")
        st.stop()
    st.session_state.checks += 1
    with st.spinner("Checking..."):
        if image is not None:
            res = asyncio.run(checker.check_image(image.getvalue(), image.type or "image/jpeg", text, lang=lang))
            rules_only = checker.local_check(res["text"], lang) if res else None
        else:
            res = asyncio.run(checker.check(text, lang=lang))
            rules_only = checker.local_check(text, lang)

    if res is None:
        st.warning(t("ocr_failed", lang))
        st.stop()

    message = t(res["risk"], lang, reason=res["reason"])
    (st.error if res["risk"] == "danger" else st.warning)(message)

    with st.expander("How Sakta decided", expanded=True):
        c1, c2 = st.columns(2)
        c1.metric("Keyword rules alone", "DANGER" if rules_only and rules_only["risk"] == "danger" else "not sure")
        c2.metric("Sakta (AI + rules)", "DANGER" if res["risk"] == "danger" else "not sure")
        st.write(f"Decided by: {LAYER_NAMES.get(res['source'], res['source'])}")
        if res.get("tricks"):
            st.write("Tricks the AI found: " + ", ".join(x.replace("_", " ") for x in res["tricks"]))
        if res.get("signals"):
            st.write("Safety rules triggered: " + ", ".join(SIGNAL_NAMES.get(x, x) for x in res["signals"]))
        if image is not None and res.get("text"):
            st.write("Text read from the screenshot: " + res["text"][:500])

st.divider()
st.caption("Sakta does not store what you paste here. Demo limited to "
           f"{MAX_CHECKS_PER_SESSION} checks per visit. Built for ForgeHacks 2026.")
