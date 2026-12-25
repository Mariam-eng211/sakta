# Sakta

Sakta is a Telegram bot that checks scam messages, links, phone numbers and
screenshots in Kyrgyz and Russian, warns the user and alerts their family
before any money is sent.

Sakta never says a message is "safe". It answers only DANGER or NOT SURE.

## What it does

- Message check: forward or paste a message, get DANGER or NOT SURE with a reason
- Screenshot check: send a WhatsApp screenshot, Sakta reads it (OCR) and checks it
- Link check: flags lookalike bank sites and suspicious domains
- Number check: numbers that users reported as scams are flagged
- Family alert: a family member joins once by link; every DANGER result alerts them.
  The alert shows the reason only, never the message itself.
- Report button: "This is a scam" saves a redacted copy (numbers and usernames hidden)
- Dashboard: checks today, scams caught, top tricks, latest results
- Kyrgyz and Russian: chosen at /start, changed with /lang

## How checks work

The bot sends the text to the team's check API (`API_URL`). If the API is not set,
is down or takes longer than `API_TIMEOUT` seconds, the bot uses its own local
rules (`checker.py`), so the demo keeps working. A strong local signal (reported
number, fake link, "safe account", request for a code) always wins.

API contract:

```
POST {API_URL}/check
request:  {"text": "...", "lang": "ru" | "ky", "user_id": "<hashed id>"}
response: {"risk": "danger" | "unsure", "reason": "one sentence", "type": "fake_bank"}
```

Any other `risk` value from the API is treated as "unsure".

## Setup

1. Install Python 3.11+ and Tesseract OCR with Russian and Kyrgyz:
   - Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-rus tesseract-ocr-kir`
   - macOS: `brew install tesseract tesseract-lang`
   - Windows: install from the UB Mannheim Tesseract build and tick Russian and Kyrgyz
2. Install packages:
   ```
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Create the bot in Telegram with @BotFather (/newbot), then:
   ```
   cp .env.example .env
   ```
   and paste the token into `BOT_TOKEN`.
4. Run the bot:
   ```
   python bot.py
   ```
5. Run the dashboard in a second terminal:
   ```
   streamlit run dashboard.py
   ```

## Tests

```
pytest -q
```

The tests cover the local checker on Russian and Kyrgyz scam and normal messages,
fake and official links, reported numbers, OCR on light and dark screenshots,
both languages having the same texts, and a full demo flow (start, family link,
scam message, family alert, report) with a fake Telegram connection.

## Before the demo

- Read `demo/demo_messages.md` and save the demo messages on Grandma's phone
- Link the Grandma and Daughter phones the day before
- Run `python scripts/seed_demo.py` so the dashboard has numbers
- Record a backup video of the demo

## Files

| File | What it is |
| --- | --- |
| `bot.py` | Telegram bot: commands, messages, screenshots, buttons, family alert |
| `checker.py` | Calls the check API; local backup rules and link check |
| `ocr.py` | Screenshot to text (dark mode and small screenshots handled) |
| `storage.py` | SQLite: users, family links, checks, reports, reported numbers |
| `texts.py` | All Russian and Kyrgyz texts (edit wording here, not in code) |
| `dashboard.py` | Streamlit dashboard |
| `scripts/seed_demo.py` | Fills the dashboard with test checks |
| `demo/demo_messages.md` | Fake demo messages based on real scam patterns |

## Privacy

- Check results store only the risk level and scam type, never the message
- Reports store a redacted copy; reported phone numbers are stored as hashes
- The API receives a hashed user id, not the Telegram id
- Logs never contain message text
- Never commit `.env` or the database
