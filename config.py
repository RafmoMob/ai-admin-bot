"""Все данные клиники — в этом файле.

Чтобы переделать бота под реальную клинику, меняется только этот файл:
название, адрес, часы, услуги, цены и ответы на вопросы. bot.py трогать не нужно.

Тексты, которые видит пациент, заданы на двух языках: "ru" и "en".
Списки услуг и вопросов идут в одинаковом порядке на обоих языках.
"""

# --- Администратор ----------------------------------------------------------
# Telegram ID администратора: сюда приходят заявки и вопросы пациентов.
# Пустая строка — демо-режим (карточку видит сам пациент).
# Узнать свой ID: написать боту /id. Админ должен хотя бы раз нажать /start в боте.
ADMIN_CHAT_ID = "1737347919"

# --- Клиника (вымышленная, для демо) -----------------------------------------
CLINIC_NAME = {
    "ru": "Стоматология BrightSmile",
    "en": "BrightSmile Dental",
}
ADDRESS = {
    "ru": "г. Караганда, ул. Примерная, 1 (адрес условный)",
    "en": "1 Primernaya St., Karaganda (placeholder address)",
}
PHONE = "+7 (700) 000-00-00"
WORK_HOURS = {
    "ru": "Пн–Сб: 09:00–19:00, Вс: выходной",
    "en": "Mon–Sat: 09:00–19:00, Sun: closed",
}

# Дни, когда клиника закрыта: 0 = понедельник ... 6 = воскресенье
CLOSED_WEEKDAYS = [6]

# Время, на которое можно записаться
TIME_SLOTS = ["09:00", "10:30", "12:00", "14:00", "15:30", "17:00", "18:00"]

# На сколько дней вперёд показывать запись
DAYS_AHEAD = 6

# --- Услуги и цены -----------------------------------------------------------
# (название, цена) — порядок на обоих языках одинаковый
SERVICES = {
    "ru": [
        ("Консультация и осмотр", "бесплатно"),
        ("Лечение кариеса", "от 12 000 ₸"),
        ("Профессиональная чистка", "от 15 000 ₸"),
        ("Удаление зуба", "от 8 000 ₸"),
        ("Отбеливание", "от 45 000 ₸"),
        ("Имплантация", "от 150 000 ₸"),
        ("Брекеты / элайнеры", "по консультации"),
    ],
    "en": [
        ("Consultation and check-up", "free"),
        ("Cavity treatment", "from 12,000 ₸"),
        ("Professional cleaning", "from 15,000 ₸"),
        ("Tooth extraction", "from 8,000 ₸"),
        ("Teeth whitening", "from 45,000 ₸"),
        ("Dental implants", "from 150,000 ₸"),
        ("Braces / aligners", "after consultation"),
    ],
}

# --- Частые вопросы ----------------------------------------------------------
# (вопрос, ответ, ключевые слова — по ним бот узнаёт вопрос в свободном тексте)
FAQ = {
    "ru": [
        (
            "Это больно?",
            "Лечим под местной анестезией — во время приёма боли нет. "
            "Если боитесь уколов, скажите врачу: сначала нанесём обезболивающий гель.",
            ["больно", "анестез", "обезбол", "укол", "боюсь", "страшно"],
        ),
        (
            "Есть ли рассрочка?",
            "Да, на лечение от 50 000 ₸ есть рассрочка без переплаты. "
            "Условия подберёт администратор на консультации.",
            ["рассрочк", "кредит", "частями", "kaspi red", "каспи"],
        ),
        (
            "Принимаете детей?",
            "Да, принимаем детей с 3 лет. Первый приём — знакомство с врачом без лечения.",
            ["дет", "ребен", "ребён", "сын", "дочь", "дочк"],
        ),
        (
            "Что делать при острой боли?",
            "С острой болью примем в день обращения. Нажмите «📅 Записаться» "
            "и выберите ближайшее время — администратор перезвонит и найдёт окно.",
            ["остра", "срочно", "сильно болит", "флюс", "опух", "экстренн"],
        ),
        (
            "Даёте гарантию?",
            "Да: на пломбы — 1 год, на импланты — от 5 лет. Гарантия прописывается в договоре.",
            ["гаранти"],
        ),
    ],
    "en": [
        (
            "Does it hurt?",
            "We treat under local anaesthesia, so you feel no pain during the visit. "
            "If you're afraid of injections, tell the dentist: we'll apply a numbing gel first.",
            ["hurt", "pain", "anesthe", "anaesthe", "injection", "afraid", "scared"],
        ),
        (
            "Can I pay in instalments?",
            "Yes, treatment from 50,000 ₸ can be paid in instalments with no extra cost. "
            "The administrator will arrange the terms at your consultation.",
            ["instal", "credit", "kaspi", "pay later", "monthly"],
        ),
        (
            "Do you treat children?",
            "Yes, we see children from age 3. The first visit is just to meet the dentist, no treatment.",
            ["child", "kid", "son", "daughter", "baby"],
        ),
        (
            "What if I have acute pain?",
            "With acute pain we'll see you the same day. Tap “📅 Book” "
            "and pick the earliest time — the administrator will call you back and find a slot.",
            ["acute", "urgent", "emergency", "swollen", "swelling", "severe"],
        ),
        (
            "Do you give a guarantee?",
            "Yes: 1 year on fillings, 5+ years on implants. The guarantee is written into the contract.",
            ["guarantee", "warranty"],
        ),
    ],
}

# Слова, по которым бот понимает, что спрашивают про цены / адрес / запись
PRICE_WORDS = {
    "ru": ["цен", "стоит", "стоимост", "сколько", "прайс", "почём", "почем"],
    "en": ["price", "cost", "how much", "fee"],
}
ADDRESS_WORDS = {
    "ru": ["адрес", "где вы", "находитесь", "как добраться", "график", "часы", "работаете", "режим"],
    "en": ["address", "where are you", "location", "located", "hours", "open", "schedule"],
}
BOOKING_WORDS = {
    "ru": ["запис", "приём", "прием", "попасть", "талон"],
    "en": ["book", "appointment", "schedule a visit", "sign up"],
}
