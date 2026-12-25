"""All user-facing text in Russian and Kyrgyz.

Voice edits this file, not the code. Rules:
- Short sentences, no technical words.
- Never tell the user a message is "safe" (безопасно / коопсуз).
- Kyrgyz wording should be checked by a native speaker before the demo.
"""

TEXTS = {
    "ru": {
        "choose_lang": "Выберите язык / Тилди тандаңыз",
        "start": (
            "Здравствуйте! Я Sakta.\n"
            "Перешлите мне подозрительное сообщение, ссылку, номер или скриншот. "
            "Я проверю его и предупрежу вашу семью.\n\n"
            "Чтобы подключить сына или дочь, нажмите /family"
        ),
        "help": (
            "Как пользоваться Sakta:\n"
            "1. Перешлите мне сообщение, ссылку или номер.\n"
            "2. Или пришлите скриншот из WhatsApp.\n"
            "3. Я отвечу: ОПАСНО или НЕ УВЕРЕН.\n\n"
            "/family - подключить семью\n"
            "/lang - сменить язык"
        ),
        "checking": "Проверяю...",
        "reading_screenshot": "Читаю скриншот...",
        "danger": "ОПАСНО: похоже на мошенничество.\n{reason}\n\nНе отправляйте деньги и коды. Позвоните семье.",
        "unsure": "НЕ УВЕРЕН: проверьте с семьёй.\n{reason}\n\nНе отправляйте деньги и коды. Позвоните в банк по номеру на обратной стороне карты.",
        "family_warned": "Мы предупредили вашу семью.",
        "btn_alert": "Предупредить семью",
        "btn_report": "Это мошенники",
        "family_invite": (
            "Отправьте эту ссылку сыну или дочери. "
            "Когда они нажмут Start, они будут получать предупреждения:\n{link}"
        ),
        "family_linked_guardian": "Готово! Вы будете получать предупреждения, если вашему близкому придёт сообщение от мошенников.",
        "family_linked_user": "{name} теперь получает ваши предупреждения.",
        "family_self": "Эту ссылку нужно отправить другому человеку из семьи.",
        "family_alert": "ВНИМАНИЕ: {name} получил(а) подозрительное сообщение.\nПричина: {reason}\n\nПозвоните сейчас.",
        "family_alert_manual": "ВНИМАНИЕ: {name} просит помощи с подозрительным сообщением.\n\nПозвоните сейчас.",
        "family_alerted": "Семья предупреждена.",
        "no_family": "Семья ещё не подключена. Нажмите /family",
        "report_thanks": "Спасибо! Это сообщение добавлено в базу мошенников.",
        "report_expired": "Спасибо! Перешлите сообщение ещё раз, чтобы мы его сохранили.",
        "ocr_failed": "Не смог прочитать текст. Пришлите скриншот крупнее или перешлите само сообщение.",
        "voice_not_supported": "Голосовые сообщения пока не проверяю. Пришлите текст или скриншот.",
        "error": "Не удалось проверить, попробуйте ещё раз.",
        "lang_set": "Язык: русский.",
    },
    "ky": {
        "choose_lang": "Тилди тандаңыз / Выберите язык",
        "start": (
            "Саламатсызбы! Мен Sakta.\n"
            "Шектүү билдирүүнү, шилтемени, номерди же скриншотту мага жөнөтүңүз. "
            "Мен текшерип, үй-бүлөңүздү эскертем.\n\n"
            "Уулуңузду же кызыңызды кошуу үчүн /family басыңыз"
        ),
        "help": (
            "Sakta кантип колдонулат:\n"
            "1. Билдирүүнү, шилтемени же номерди мага жөнөтүңүз.\n"
            "2. Же WhatsApp'тан скриншот жөнөтүңүз.\n"
            "3. Мен жооп берем: КООПТУУ же ТАК ЭМЕС.\n\n"
            "/family - үй-бүлөнү кошуу\n"
            "/lang - тилди алмаштыруу"
        ),
        "checking": "Текшерип жатам...",
        "reading_screenshot": "Скриншотту окуп жатам...",
        "danger": "КООПТУУ: бул алдамчылыкка окшош.\n{reason}\n\nАкча же коддорду жөнөтпөңүз. Үй-бүлөңүзгө чалыңыз.",
        "unsure": "ТАК ЭМЕС: үй-бүлөңүз менен текшериңиз.\n{reason}\n\nАкча же коддорду жөнөтпөңүз. Банкка картаңыздын артындагы номер аркылуу чалыңыз.",
        "family_warned": "Үй-бүлөңүздү эскерттик.",
        "btn_alert": "Үй-бүлөнү эскертүү",
        "btn_report": "Бул алдамчылар",
        "family_invite": (
            "Бул шилтемени уулуңузга же кызыңызга жөнөтүңүз. "
            "Алар Start басканда, эскертүүлөрдү алышат:\n{link}"
        ),
        "family_linked_guardian": "Даяр! Жакыныңызга алдамчылардан билдирүү келсе, эскертүү аласыз.",
        "family_linked_user": "{name} эми сиздин эскертүүлөрүңүздү алат.",
        "family_self": "Бул шилтемени үй-бүлөңүздөгү башка адамга жөнөтүңүз.",
        "family_alert": "КӨҢҮЛ БУРУҢУЗ: {name} шектүү билдирүү алды.\nСебеби: {reason}\n\nАзыр чалыңыз.",
        "family_alert_manual": "КӨҢҮЛ БУРУҢУЗ: {name} шектүү билдирүү боюнча жардам сурап жатат.\n\nАзыр чалыңыз.",
        "family_alerted": "Үй-бүлө эскертилди.",
        "no_family": "Үй-бүлө али кошула элек. /family басыңыз",
        "report_thanks": "Рахмат! Бул билдирүү алдамчылар базасына кошулду.",
        "report_expired": "Рахмат! Сактап калуубуз үчүн билдирүүнү кайра жөнөтүңүз.",
        "ocr_failed": "Текстти окуй албадым. Скриншотту чоңураак жөнөтүңүз же билдирүүнүн өзүн жөнөтүңүз.",
        "voice_not_supported": "Үн билдирүүлөрүн азырынча текшербейм. Текст же скриншот жөнөтүңүз.",
        "error": "Текшере албадым, кайра аракет кылыңыз.",
        "lang_set": "Тил: кыргызча.",
    },
    "en": {
        "choose_lang": "Choose a language / Тилди тандаңыз / Выберите язык",
        "start": (
            "Hello! I am Sakta.\n"
            "Forward me a suspicious message, link, phone number or screenshot. "
            "I will check it and warn your family.\n\n"
            "To connect your son or daughter, press /family"
        ),
        "help": (
            "How to use Sakta:\n"
            "1. Forward me a message, link or phone number.\n"
            "2. Or send a screenshot from WhatsApp.\n"
            "3. I answer: DANGER or NOT SURE.\n\n"
            "/family - connect your family\n"
            "/lang - change language"
        ),
        "checking": "Checking...",
        "reading_screenshot": "Reading the screenshot...",
        "danger": "DANGER: this looks like a scam.\n{reason}\n\nDo not send money or codes. Call your family.",
        "unsure": "NOT SURE: check with your family.\n{reason}\n\nDo not send money or codes. Call your bank on the number on the back of your card.",
        "family_warned": "We have warned your family.",
        "btn_alert": "Warn my family",
        "btn_report": "This is a scam",
        "family_invite": (
            "Send this link to your son or daughter. "
            "When they press Start, they will get warnings:\n{link}"
        ),
        "family_linked_guardian": "Done! You will get a warning if your relative receives a scam message.",
        "family_linked_user": "{name} now gets your warnings.",
        "family_self": "Send this link to another person in your family.",
        "family_alert": "WARNING: {name} received a suspicious message.\nReason: {reason}\n\nCall them now.",
        "family_alert_manual": "WARNING: {name} is asking for help with a suspicious message.\n\nCall them now.",
        "family_alerted": "Your family has been warned.",
        "no_family": "No family connected yet. Press /family",
        "report_thanks": "Thank you! This message was added to the scam database.",
        "report_expired": "Thank you! Please forward the message again so we can save it.",
        "ocr_failed": "I could not read the text. Send a bigger screenshot or forward the message itself.",
        "voice_not_supported": "I cannot check voice messages yet. Send text or a screenshot.",
        "error": "I could not check it. Please try again.",
        "lang_set": "Language: English.",
    },
}

# Reasons used by the local backup checker (checker.py).
REASONS = {
    "safe_account": {
        "ru": "Банки и ГКНБ никогда не просят переводить деньги на «защищённый» или «резервный» счёт.",
        "ky": "Банктар жана УКМК эч качан акчаны «корголгон» же «резервдик» эсепке которууну суранышпайт.",
        "en": "Banks and the GKNB never ask you to move money to a 'safe' or 'reserve' account.",
    },
    "code_request": {
        "ru": "Просят код из СМС. Настоящий банк никогда не спрашивает коды.",
        "ky": "СМСтеги кодду сурашууда. Чыныгы банк эч качан кодду сурабайт.",
        "en": "They are asking for an SMS code. A real bank never asks for codes.",
    },
    "bad_link": {
        "ru": "Ссылка похожа на поддельный сайт банка или государственного органа.",
        "ky": "Шилтеме банктын же мамлекеттик органдын жасалма сайтына окшош.",
        "en": "This link looks like a fake bank or government website.",
    },
    "reported_number": {
        "ru": "Этот номер уже отмечали как номер мошенников.",
        "ky": "Бул номерди мурда алдамчылардын номери деп белгилешкен.",
        "en": "People have already reported this number as a scam number.",
    },
    "fake_authority": {
        "ru": "Пишут от имени банка, милиции или ГКНБ. Мошенники часто так делают.",
        "ky": "Банктын, милициянын же УКМКнын атынан жазышууда. Алдамчылар көп ушундай кылышат.",
        "en": "They write in the name of a bank, the police or the GKNB. Scammers often do this.",
    },
    "urgency": {
        "ru": "Вас торопят. Мошенники давят срочностью, чтобы вы не успели подумать.",
        "ky": "Сизди шаштырышууда. Алдамчылар ойлонууга убакыт бербөө үчүн шаштырышат.",
        "en": "They are rushing you. Scammers use pressure so you have no time to think.",
    },
    "card_blocked": {
        "ru": "Пишут, что карта заблокирована. Это частый трюк мошенников.",
        "ky": "Карта бөгөттөлдү деп жазышууда. Бул алдамчылардын көп колдонгон амалы.",
        "en": "They say your card is blocked. This is a common scam trick.",
    },
    "fake_loan": {
        "ru": "Обещают кредит или займ без проверок. Так часто начинается обман.",
        "ky": "Текшерүүсүз насыя же карыз убада кылышууда. Алдамчылык көп ушундан башталат.",
        "en": "They promise a loan with no checks. Scams often start this way.",
    },
    "prize": {
        "ru": "Сообщают о выигрыше или подарке. За «приз» потом просят оплату.",
        "ky": "Утуш же белек жөнүндө айтышууда. Кийин «байге» үчүн акча сурашат.",
        "en": "They say you won a prize or gift. Later they ask you to pay for it.",
    },
    "relative": {
        "ru": "Кто-то называет себя родственником и просит деньги. Позвоните ему сами.",
        "ky": "Кимдир бирөө тууганмын деп акча сурап жатат. Ага өзүңүз чалыңыз.",
        "en": "Someone says they are your relative and asks for money. Call them yourself.",
    },
    "unknown_number": {
        "ru": "Этого номера нет в нашей базе. Это не значит, что он настоящий.",
        "ky": "Бул номер биздин базада жок. Бул анын чыныгы экенин билдирбейт.",
        "en": "This number is not in our database. That does not mean it is real.",
    },
    "nothing_found": {
        "ru": "Явных признаков мошенничества не нашёл, но это не гарантия.",
        "ky": "Алдамчылыктын ачык белгилерин тапкан жокмун, бирок бул кепилдик эмес.",
        "en": "I found no clear signs of a scam, but this is not a guarantee.",
    },
}


def t(key: str, lang: str = "ru", **kwargs) -> str:
    lang = lang if lang in TEXTS else "ru"
    text = TEXTS[lang][key]
    return text.format(**kwargs) if kwargs else text


def reason(key: str, lang: str = "ru") -> str:
    lang = lang if lang in ("ru", "ky", "en") else "ru"
    return REASONS[key][lang]
