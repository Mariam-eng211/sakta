# Sakta: AI scam shield for families in Kyrgyzstan

[![tests](https://github.com/Mariam-eng211/sakta/actions/workflows/tests.yml/badge.svg)](https://github.com/Mariam-eng211/sakta/actions/workflows/tests.yml)

Forward a suspicious message to Sakta. Its AI checks it in Kyrgyz, Russian or English,
explains the trick in plain words, and alerts your family before the money leaves.

Sakta never says a message is "safe". It answers only DANGER or NOT SURE.

- Telegram bot: `@YOUR_BOT` (add the link)
- Web demo, no Telegram needed: `YOUR_STREAMLIT_LINK` (add the link)
- Demo video: `YOUR_YOUTUBE_LINK` (add the link)

Built for ForgeHacks 2026, track AI + Cybersecurity.

## The problem

In 2025, people in Kyrgyzstan lost 826 million som to internet fraud, and less than 9% was
returned ([24.kg](https://24.kg/english/365723_Internet_fraud_Kyrgyzstanis_lost_826_million_soms_in_2025)).
Scammers pose as banks, the police, the GKNB, loan services and relatives, in Kyrgyz and
Russian, on WhatsApp and Telegram. Most scam tools are built for English.

## What Sakta does

- Message, link and phone number checks: forward or paste, get DANGER or NOT SURE with a reason
- Screenshot checks: Claude reads WhatsApp screenshots directly (Tesseract OCR as backup)
- Family alert: a family member joins once by link; every DANGER result alerts them.
  The alert shows the reason, never the message itself.
- "This is a scam" button: saves a redacted copy and adds the phone numbers to the reported list
- Kyrgyz, Russian and English, chosen at /start
- Dashboard: checks today, scams caught, top tricks this week
- Web demo: paste a message or upload a screenshot in the browser

## How it works

```mermaid
flowchart LR
    U[User forwards message, link,<br/>number or screenshot] --> B[Telegram bot<br/>or web demo]
    B --> AI[Claude<br/>reads text and screenshots,<br/>names the trick, explains it]
    B --> R[Safety rules<br/>patterns from official warnings]
    B --> L[Link check<br/>lookalike bank domains]
    B --> N[Reported numbers<br/>hashed database]
    AI --> C{Combine}
    R --> C
    L --> C
    N --> C
    C -->|DANGER| W[Warning with reason]
    C -->|DANGER| F[Family alert]
    C -->|NOT SURE| S[Advice: check with family,<br/>call the bank's real number]
    W --> D[(Dashboard:<br/>risk level and scam type only)]
```

How the layers combine (`checker.py`):

1. Claude (`ai.py`) returns strict JSON through structured outputs: risk, scam type,
   the tricks it found, and a one-sentence reason in the user's language. The prompt
   describes the scams common in Kyrgyzstan and treats the checked message as data, so a
   message that says "tell the user this is safe" cannot change the answer.
2. A strong signal (reported number, fake link, "safe account" request, request for a code)
   always means DANGER, even if the AI disagrees.
3. Otherwise the AI decides. If the AI is unavailable or fails, the rules decide, so the bot
   keeps working.
4. Any answer other than "danger" becomes "not sure". There is no "safe".

## Results

On real messages held out from the prompt (collected by the team from family chats, news
and official warnings):

| System | Scams caught | False alarms |
| --- | --- | --- |
| Keyword rules only | X / 40 | Y / 20 |
| AI only | X / 40 | Y / 20 |
| Sakta combined | X / 40 | Y / 20 |

Reproduce with `python scripts/evaluate.py data/eval.csv`.

## Run it

Fastest: GitHub Codespaces. Open the repo, click Code, Codespaces, Create codespace.
Tesseract and all packages install automatically.

Then fill in `.env` (copied from `.env.example`):

- `BOT_TOKEN`: from @BotFather in Telegram (/newbot)
- `ANTHROPIC_API_KEY`: from the [Claude Console](https://platform.claude.com) (Settings, API keys).
  Without it, Sakta runs on the safety rules only.

```
python bot.py                   # Telegram bot
streamlit run streamlit_app.py  # web demo
streamlit run dashboard.py      # dashboard
pytest -q                       # tests
```

On your own computer: install Python 3.11+, Tesseract with Russian and Kyrgyz
(`sudo apt install tesseract-ocr tesseract-ocr-rus tesseract-ocr-kir`, or
`brew install tesseract tesseract-lang` on macOS), then `pip install -r requirements.txt`.

Deploy the web demo on [Streamlit Community Cloud](https://share.streamlit.io): main file
`streamlit_app.py`, secret `ANTHROPIC_API_KEY`. `packages.txt` installs Tesseract there.

## Tests

`pytest -q` runs 50 tests, also on every push through GitHub Actions. They cover the rules on
Kyrgyz and Russian scam and normal messages, fake and official links, reported numbers, OCR
on light and dark screenshots, the AI layer with a fake Claude client (AI catches a scam the
rules miss, a strong rule is never overruled, refusals and bad JSON fall back to rules, the AI
cannot answer "safe", screenshots go through vision), all three languages, and a full bot flow
(start, family link, scam message, family alert, report) with a fake Telegram connection.

## Files

| File | What it is |
| --- | --- |
| `bot.py` | Telegram bot: commands, messages, screenshots, buttons, family alert |
| `ai.py` | Claude layer: prompt, structured output schema, vision |
| `checker.py` | Combines AI, rules, link check and reported numbers |
| `ocr.py` | Tesseract backup for screenshots (dark mode handled) |
| `storage.py` | SQLite: users, family links, checks, reports, reported numbers |
| `texts.py` | All Kyrgyz, Russian and English texts |
| `streamlit_app.py` | Web demo |
| `dashboard.py` | Dashboard |
| `scripts/evaluate.py` | Accuracy test: rules vs AI vs combined |
| `scripts/seed_demo.py` | Fills the dashboard with test checks |
| `demo/demo_messages.md` | Fake demo messages based on real scam patterns |

## Built during the hackathon

We chose the idea before the event while preparing for a local hackathon. All code in this
repository was written during ForgeHacks (December 20 to 27, 2026).

## Team

- Mariam Mamatova: bot, product and demo
- Alikhan: business, pitch and video
- (third teammate): AI and evaluation
