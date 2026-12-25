"""Fill the dashboard with test checks before the demo.

Runs real example messages through the local checker so the numbers are honest
test results, not made up. Usage:  python scripts/seed_demo.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import checker  # noqa: E402
import storage  # noqa: E402

EXAMPLES = [
    "Ваша карта заблокирована. Срочно переведите деньги на безопасный счёт.",
    "Служба безопасности банка. Назовите код из СМС.",
    "Следователь ГКНБ: срочно сообщите о ваших кредитах.",
    "Кредит одобрен! Займ без проверок, срочно.",
    "Подтвердите карту: http://mbank-kg.top/verify",
    "Мама, я попал в беду, срочно переведи деньги",
    "Картаңыз бөгөттөлдү. Акчаңызды коопсуз эсепке которуңуз.",
    "Сиз утуп алдыңыз! Байгени алуу үчүн тез арада төлөңүз.",
    "Вы выиграли iPhone! Оплатите доставку срочно.",
    "Национальный банк: подозрительная операция, срочно позвоните.",
    "Ваш аккаунт удалят, войдите: optimabenk.kg/login",
    "Займ без проверок за 5 минут, кредит одобрен",
    "Привет, ты придёшь на ужин?",
    "Скидка 20% в нашем магазине до воскресенья.",
    "Эртең саат бешке чейин үйгө кел.",
]

conn = storage.connect()
for text in EXAMPLES:
    res = checker.local_check(text, "ru", conn)
    storage.save_check(conn, res["risk"], res["type"], "text", "seed")
    print(f'{res["risk"]:7} {res["type"]:15} {text[:50]}')
