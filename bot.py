"""Демо-бот «администратор стоматологии».

Что умеет:
  • при /start даёт выбрать язык: русский или английский;
  • записывает на приём: услуга → день → время → имя → телефон;
  • показывает цены, адрес и часы работы;
  • отвечает на частые вопросы — и по кнопкам, и на свободный текст;
  • всё, что не понял, передаёт администратору;
  • работает круглосуточно: заявка в 23:40 не теряется.

Карточки для администратора всегда приходят на русском,
на каком бы языке ни общался пациент.

Запуск:
  1. pip install -r requirements.txt
  2. задать переменную окружения BOT_TOKEN (токен от @BotFather)
  3. python bot.py

ADMIN_CHAT_ID (в config.py или переменной окружения) — ID администратора. Если он не задан, бот работает
в демо-режиме: карточку заявки, которую получил бы администратор, он показывает
самому пользователю. Так владелец клиники сразу видит обе стороны.
"""

import asyncio
import html
import logging
import os
import re
from datetime import date, datetime, timedelta, timezone

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config

BOT_TOKEN = os.getenv("BOT_TOKEN")
# ID админа: из переменной окружения или из config.py. Пусто — демо-режим.
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID") or str(config.ADMIN_CHAT_ID).strip()

KZ_TIME = timezone(timedelta(hours=5))  # весь Казахстан живёт по UTC+5

DEFAULT_LANG = "ru"
ADMIN_LANG = "ru"  # язык карточек для администратора

# Выбранный язык каждого пользователя (user_id -> "ru"/"en").
# Хранится в памяти: после перезапуска бота по умолчанию снова русский.
USER_LANG: dict[int, str] = {}

# --- Все тексты, которые видит пользователь ----------------------------------

T = {
    "ru": {
        "weekdays": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
        "today": "Сегодня",
        "tomorrow": "Завтра",
        "btn_book": "📅 Записаться",
        "btn_prices": "💰 Цены",
        "btn_address": "📍 Адрес и часы",
        "btn_faq": "❓ Частые вопросы",
        "btn_admin": "👩‍⚕️ Администратор",
        "btn_phone": "📱 Отправить мой номер",
        "welcome": (
            "Здравствуйте! Я онлайн-администратор клиники\n<b>{clinic}</b>.\n\n"
            "Отвечаю сразу и круглосуточно: запишу на приём, подскажу цены и адрес.\n\n"
            "<i>Это демо-бот: название, адрес и цены вымышленные.</i>"
        ),
        "cancel": "Отменил. Чем ещё помочь?",
        "prices_title": "💰 <b>Цены</b>",
        "prices_note": "Точную стоимость врач назовёт после осмотра.",
        "addr_label": "Адрес",
        "hours_label": "Часы работы",
        "phone_label": "Телефон",
        "ask_service": "На какую услугу вас записать?",
        "choose_faq": "Выберите вопрос:",
        "ask_admin": "Напишите ваш вопрос одним сообщением — я передам его администратору.",
        "service_chosen": "Услуга: <b>{name}</b> ({price})\n\nНа какой день?",
        "day_chosen": "День: <b>{day}</b>\n\nВыберите удобное время:",
        "time_chosen": "Время: <b>{slot}</b>\n\nКак к вам обращаться?",
        "ask_phone": "Оставьте номер телефона — нажмите кнопку ниже или напишите его текстом.",
        "bad_phone": "Не похоже на номер телефона. Пример: +7 701 123 45 67",
        "booked": (
            "✅ <b>Вы записаны!</b>\n\n"
            "Услуга: {service}\n"
            "Когда: {day} в {time}\n"
            "Адрес: {address}\n\n"
            "Администратор перезвонит, чтобы подтвердить запись."
        ),
        "question_sent": "Передал администратору — он ответит вам в рабочее время.",
        "unknown": (
            "Этот вопрос я передал администратору — он ответит в рабочее время.\n"
            "А записаться, узнать цены и адрес можно прямо сейчас — кнопки ниже."
        ),
        "demo_admin": "👇 <i>Демо: вот что в эту же секунду получает администратор клиники</i>\n\n",
    },
    "en": {
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "today": "Today",
        "tomorrow": "Tomorrow",
        "btn_book": "📅 Book",
        "btn_prices": "💰 Prices",
        "btn_address": "📍 Address & hours",
        "btn_faq": "❓ FAQ",
        "btn_admin": "👩‍⚕️ Administrator",
        "btn_phone": "📱 Share my number",
        "welcome": (
            "Hello! I'm the online administrator of\n<b>{clinic}</b>.\n\n"
            "I reply instantly, 24/7: I can book you an appointment and tell you our prices and address.\n\n"
            "<i>This is a demo bot: the name, address and prices are fictional.</i>"
        ),
        "cancel": "Cancelled. How else can I help?",
        "prices_title": "💰 <b>Prices</b>",
        "prices_note": "The dentist will give you the exact cost after the check-up.",
        "addr_label": "Address",
        "hours_label": "Opening hours",
        "phone_label": "Phone",
        "ask_service": "Which service would you like to book?",
        "choose_faq": "Choose a question:",
        "ask_admin": "Write your question in one message and I'll pass it to the administrator.",
        "service_chosen": "Service: <b>{name}</b> ({price})\n\nWhich day?",
        "day_chosen": "Day: <b>{day}</b>\n\nChoose a convenient time:",
        "time_chosen": "Time: <b>{slot}</b>\n\nWhat's your name?",
        "ask_phone": "Please leave your phone number — tap the button below or type it.",
        "bad_phone": "That doesn't look like a phone number. Example: +7 701 123 45 67",
        "booked": (
            "✅ <b>You're booked!</b>\n\n"
            "Service: {service}\n"
            "When: {day} at {time}\n"
            "Address: {address}\n\n"
            "The administrator will call you to confirm."
        ),
        "question_sent": "Passed to the administrator — they'll reply during working hours.",
        "unknown": (
            "I've passed this question to the administrator — they'll reply during working hours.\n"
            "You can book, check prices and our address right now — use the buttons below."
        ),
        "demo_admin": "👇 <i>Demo: this is what the clinic administrator receives at the same moment</i>\n\n",
    },
}

LANG_PROMPT = "Выберите язык / Choose your language:"

router = Router()


def lang_of(user_id: int) -> str:
    return USER_LANG.get(user_id, DEFAULT_LANG)


def tr(lang: str, key: str) -> str:
    return T[lang][key]


def menu_texts(key: str) -> set[str]:
    """Текст кнопки меню на всех языках — чтобы кнопка работала при любом языке."""
    return {T[lang][key] for lang in T}


class Booking(StatesGroup):
    """Шаги записи. Бот помнит, на каком шаге находится каждый пользователь."""

    service = State()
    day = State()
    time = State()
    name = State()
    phone = State()


class AskAdmin(StatesGroup):
    question = State()


# --- Клавиатуры --------------------------------------------------------------

def language_keyboard():
    kb = InlineKeyboardBuilder()
    kb.button(text="🇷🇺 Русский", callback_data="lang:ru")
    kb.button(text="🇬🇧 English", callback_data="lang:en")
    kb.adjust(2)
    return kb.as_markup()


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "btn_book"))],
            [KeyboardButton(text=tr(lang, "btn_prices")), KeyboardButton(text=tr(lang, "btn_address"))],
            [KeyboardButton(text=tr(lang, "btn_faq")), KeyboardButton(text=tr(lang, "btn_admin"))],
        ],
        resize_keyboard=True,
    )


def phone_keyboard(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=tr(lang, "btn_phone"), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def services_keyboard(lang: str):
    kb = InlineKeyboardBuilder()
    for i, (name, _price) in enumerate(config.SERVICES[lang]):
        kb.button(text=name, callback_data=f"svc:{i}")
    kb.adjust(1)
    return kb.as_markup()


def day_label(lang: str, day: date) -> str:
    """Подпись дня: «Сегодня, 19.12», «Завтра, 20.12» или «Пн, 21.12»."""
    today = datetime.now(KZ_TIME).date()
    if day == today:
        prefix = tr(lang, "today")
    elif day == today + timedelta(days=1):
        prefix = tr(lang, "tomorrow")
    else:
        prefix = T[lang]["weekdays"][day.weekday()]
    return f"{prefix}, {day.strftime('%d.%m')}"


def days_keyboard(lang: str):
    """Ближайшие рабочие дни, начиная с сегодняшнего."""
    kb = InlineKeyboardBuilder()
    today = datetime.now(KZ_TIME).date()
    for i in range(config.DAYS_AHEAD + 1):
        day = today + timedelta(days=i)
        if day.weekday() in config.CLOSED_WEEKDAYS:
            continue
        kb.button(text=day_label(lang, day), callback_data=f"day:{day.isoformat()}")
    kb.adjust(2)
    return kb.as_markup()


def times_keyboard():
    kb = InlineKeyboardBuilder()
    for slot in config.TIME_SLOTS:
        kb.button(text=slot, callback_data=f"time:{slot}")
    kb.adjust(3)
    return kb.as_markup()


def faq_keyboard(lang: str):
    kb = InlineKeyboardBuilder()
    for i, (question, _answer, _words) in enumerate(config.FAQ[lang]):
        kb.button(text=question, callback_data=f"faq:{i}")
    kb.adjust(1)
    return kb.as_markup()


# --- Тексты ------------------------------------------------------------------

def prices_text(lang: str) -> str:
    lines = [f"• {name} — {price}" for name, price in config.SERVICES[lang]]
    return tr(lang, "prices_title") + "\n\n" + "\n".join(lines) + "\n\n" + tr(lang, "prices_note")


def address_text(lang: str) -> str:
    return (
        f"📍 <b>{config.CLINIC_NAME[lang]}</b>\n\n"
        f"{tr(lang, 'addr_label')}: {config.ADDRESS[lang]}\n"
        f"{tr(lang, 'hours_label')}: {config.WORK_HOURS[lang]}\n"
        f"{tr(lang, 'phone_label')}: {config.PHONE}"
    )


def contains_any(text: str, words: list[str]) -> bool:
    return any(word in text for word in words)


async def notify_admin(bot: Bot, message: Message, card: str) -> None:
    """Отправляет карточку администратору. В демо-режиме — самому пользователю."""
    if ADMIN_CHAT_ID:
        await bot.send_message(ADMIN_CHAT_ID, card)
    else:
        lang = lang_of(message.from_user.id)
        await message.answer(tr(lang, "demo_admin") + card)


# --- Старт и выбор языка -----------------------------------------------------
# Эти обработчики стоят первыми и не привязаны к шагу записи,
# поэтому кнопки меню работают всегда — даже посреди записи.

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(LANG_PROMPT, reply_markup=language_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def choose_language(callback: CallbackQuery, state: FSMContext) -> None:
    lang = callback.data.split(":", 1)[1]
    if lang not in T:
        lang = DEFAULT_LANG
    USER_LANG[callback.from_user.id] = lang
    await state.clear()
    await callback.message.delete()
    await callback.message.answer(
        tr(lang, "welcome").format(clinic=config.CLINIC_NAME[lang]),
        reply_markup=main_menu(lang),
    )
    await callback.answer()


@router.message(Command("id"))
async def cmd_id(message: Message) -> None:
    """Показывает Telegram ID — чтобы вписать его в config.ADMIN_CHAT_ID."""
    await message.answer(f"Ваш Telegram ID / Your Telegram ID: <code>{message.from_user.id}</code>")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await message.answer(tr(lang, "cancel"), reply_markup=main_menu(lang))


@router.message(F.text.in_(menu_texts("btn_book")))
async def start_booking(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await state.set_state(Booking.service)
    await message.answer(tr(lang, "ask_service"), reply_markup=services_keyboard(lang))


@router.message(F.text.in_(menu_texts("btn_prices")))
async def show_prices(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await message.answer(prices_text(lang), reply_markup=main_menu(lang))


@router.message(F.text.in_(menu_texts("btn_address")))
async def show_address(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await message.answer(address_text(lang), reply_markup=main_menu(lang))


@router.message(F.text.in_(menu_texts("btn_faq")))
async def show_faq(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await message.answer(tr(lang, "choose_faq"), reply_markup=faq_keyboard(lang))


@router.message(F.text.in_(menu_texts("btn_admin")))
async def ask_admin(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await state.set_state(AskAdmin.question)
    await message.answer(tr(lang, "ask_admin"))


@router.callback_query(F.data.startswith("faq:"))
async def answer_faq(callback: CallbackQuery) -> None:
    lang = lang_of(callback.from_user.id)
    question, answer, _words = config.FAQ[lang][int(callback.data.split(":", 1)[1])]
    await callback.message.answer(f"<b>{question}</b>\n\n{answer}")
    await callback.answer()


# --- Запись на приём ---------------------------------------------------------

@router.callback_query(Booking.service, F.data.startswith("svc:"))
async def choose_service(callback: CallbackQuery, state: FSMContext) -> None:
    lang = lang_of(callback.from_user.id)
    index = int(callback.data.split(":", 1)[1])
    name, price = config.SERVICES[lang][index]
    await state.update_data(service=index)
    await state.set_state(Booking.day)
    await callback.message.edit_text(
        tr(lang, "service_chosen").format(name=name, price=price), reply_markup=days_keyboard(lang)
    )
    await callback.answer()


@router.callback_query(Booking.day, F.data.startswith("day:"))
async def choose_day(callback: CallbackQuery, state: FSMContext) -> None:
    lang = lang_of(callback.from_user.id)
    day = callback.data.split(":", 1)[1]  # дата в формате ГГГГ-ММ-ДД
    await state.update_data(day=day)
    await state.set_state(Booking.time)
    await callback.message.edit_text(
        tr(lang, "day_chosen").format(day=day_label(lang, date.fromisoformat(day))),
        reply_markup=times_keyboard(),
    )
    await callback.answer()


@router.callback_query(Booking.time, F.data.startswith("time:"))
async def choose_time(callback: CallbackQuery, state: FSMContext) -> None:
    lang = lang_of(callback.from_user.id)
    slot = callback.data.split(":", 1)[1]
    await state.update_data(time=slot)
    await state.set_state(Booking.name)
    await callback.message.edit_text(tr(lang, "time_chosen").format(slot=slot))
    await callback.answer()


@router.message(Booking.name, F.text)
async def enter_name(message: Message, state: FSMContext) -> None:
    lang = lang_of(message.from_user.id)
    await state.update_data(name=message.text.strip()[:60])
    await state.set_state(Booking.phone)
    await message.answer(tr(lang, "ask_phone"), reply_markup=phone_keyboard(lang))


@router.message(Booking.phone, F.contact | F.text)
async def enter_phone(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = lang_of(message.from_user.id)
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text.strip()
        # Простая проверка: в номере должно быть хотя бы 10 цифр
        if len(re.sub(r"\D", "", phone)) < 10:
            await message.answer(tr(lang, "bad_phone"))
            return

    data = await state.get_data()
    await state.clear()
    day = date.fromisoformat(data["day"])

    await message.answer(
        tr(lang, "booked").format(
            service=config.SERVICES[lang][data["service"]][0],
            day=day_label(lang, day),
            time=data["time"],
            address=config.ADDRESS[lang],
        ),
        reply_markup=main_menu(lang),
    )

    # Карточка для администратора — всегда на русском
    now = datetime.now(KZ_TIME).strftime("%d.%m %H:%M")
    card = (
        "🆕 <b>Новая запись</b>\n\n"
        f"Пациент: {html.escape(data['name'])}\n"
        f"Телефон: {html.escape(phone)}\n"
        f"Услуга: {config.SERVICES[ADMIN_LANG][data['service']][0]}\n"
        f"Когда: {day_label(ADMIN_LANG, day)} в {data['time']}\n"
        f"Язык пациента: {'русский' if lang == 'ru' else 'английский'}\n"
        f"Заявка пришла: {now}"
    )
    await notify_admin(bot, message, card)


# --- Вопрос администратору ---------------------------------------------------

def question_card(message: Message) -> str:
    user = html.escape(message.from_user.full_name)
    return f"💬 <b>Вопрос от пациента</b> ({user})\n\n{html.escape(message.text)}"


@router.message(AskAdmin.question, F.text)
async def forward_question(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = lang_of(message.from_user.id)
    await state.clear()
    await message.answer(tr(lang, "question_sent"), reply_markup=main_menu(lang))
    await notify_admin(bot, message, question_card(message))


# --- Свободный текст ---------------------------------------------------------
# Сюда попадает всё, что не поймали обработчики выше.

@router.message(F.text)
async def free_text(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = lang_of(message.from_user.id)
    text = message.text.lower()

    for question, answer, words in config.FAQ[lang]:
        if contains_any(text, words):
            await message.answer(f"<b>{question}</b>\n\n{answer}")
            return

    if contains_any(text, config.BOOKING_WORDS[lang]):
        await start_booking(message, state)
    elif contains_any(text, config.PRICE_WORDS[lang]):
        await message.answer(prices_text(lang))
    elif contains_any(text, config.ADDRESS_WORDS[lang]):
        await message.answer(address_text(lang))
    else:
        await message.answer(tr(lang, "unknown"), reply_markup=main_menu(lang))
        await notify_admin(bot, message, question_card(message))


async def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("Не задан BOT_TOKEN. Получите токен у @BotFather и задайте переменную окружения.")
    logging.basicConfig(level=logging.INFO)
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
