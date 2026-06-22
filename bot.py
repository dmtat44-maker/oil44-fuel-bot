import asyncio
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from dotenv import load_dotenv


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
SHOP_NAME = os.getenv("SHOP_NAME", "Fuel Bot").strip()

PRICE_92 = int(os.getenv("PRICE_92", "58"))
PRICE_95 = int(os.getenv("PRICE_95", "62"))

DB_PATH = Path("orders.db")

if not BOT_TOKEN:
    raise RuntimeError("Не указан BOT_TOKEN в .env")

if not ADMIN_CHAT_ID:
    raise RuntimeError("Не указан ADMIN_CHAT_ID в .env")


router = Router()


class OrderState(StatesGroup):
    choosing_fuel = State()
    choosing_volume = State()
    entering_custom_volume = State()
#    entering_city = State()
    entering_phone = State()
    confirming = State()


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                username TEXT,
                fuel_type TEXT NOT NULL,
                liters INTEGER NOT NULL,
                price_per_liter INTEGER NOT NULL,
                total_amount INTEGER NOT NULL,
       #         city TEXT NOT NULL,
                phone TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_order(data: dict, message: Message) -> int:
    username = message.from_user.username if message.from_user else None
    telegram_id = message.from_user.id if message.from_user else 0
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO orders (
                telegram_id, username, fuel_type, liters, price_per_liter,
                total_amount, city, phone, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                telegram_id,
                username,
                data["fuel_type"],
                data["liters"],
                data["price_per_liter"],
                data["total_amount"],
      #          data["city"],
                data["phone"],
                "new",
                created_at,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_user_orders(telegram_id: int, limit: int = 5) -> list[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            SELECT id, fuel_type, liters, total_amount, city, status, created_at
            FROM orders
            WHERE telegram_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (telegram_id, limit),
        )
        return cursor.fetchall()


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⛽ Купить топливо", callback_data="buy")],
            [InlineKeyboardButton(text="📊 Цены сегодня", callback_data="prices")],
            [InlineKeyboardButton(text="📦 Мои заказы", callback_data="my_orders")],
            [InlineKeyboardButton(text="💬 Связаться с оператором", callback_data="operator")],
        ]
    )


def fuel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"АИ-92 — {PRICE_92} ₽/л", callback_data="fuel:АИ-92")],
            [InlineKeyboardButton(text=f"АИ-95 — {PRICE_95} ₽/л", callback_data="fuel:АИ-95")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
        ]
    )


def volume_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="10 л", callback_data="volume:10"),
                InlineKeyboardButton(text="20 л", callback_data="volume:20"),
            ],
            [
                InlineKeyboardButton(text="50 л", callback_data="volume:50"),
                InlineKeyboardButton(text="100 л", callback_data="volume:100"),
            ],
            [InlineKeyboardButton(text="Свой объём", callback_data="volume:custom")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_order")],
        ]
    )


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить заявку", callback_data="confirm_order")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_order")],
        ]
    )


def phone_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить номер из Telegram", request_contact=True)],
            [KeyboardButton(text="Ввести номер вручную")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def calc_price(fuel_type: str, liters: int) -> tuple[int, int]:
    price = PRICE_92 if fuel_type == "АИ-92" else PRICE_95
    total = price * liters
    return price, total


async def show_main(target: Message | CallbackQuery) -> None:
    text = (
        f"⛽ <b>{SHOP_NAME}</b>\n\n"
        "Бот для оформления заявки на бензин АИ-92 и АИ-95.\n"
        "Выберите действие:"
    )

    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=main_menu())
    else:
        await target.answer(text, reply_markup=main_menu())


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await show_main(message)


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await show_main(message)


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await show_main(callback)
    await callback.answer()


@router.callback_query(F.data == "buy")
async def buy(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OrderState.choosing_fuel)
    await callback.message.edit_text(
        "Выберите тип топлива:",
        reply_markup=fuel_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "prices")
async def prices(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        f"📊 <b>Цены сегодня</b>\n\n"
        f"АИ-92 — <b>{PRICE_92} ₽/л</b>\n"
        f"АИ-95 — <b>{PRICE_95} ₽/л</b>\n\n"
        "Финальная цена подтверждается оператором после заявки.",
        reply_markup=main_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "operator")
async def operator(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "💬 Оставьте заявку через раздел «Купить топливо», "
        "и оператор свяжется с вами для подтверждения цены, наличия и способа получения.",
        reply_markup=main_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "my_orders")
async def my_orders(callback: CallbackQuery) -> None:
    telegram_id = callback.from_user.id
    orders = get_user_orders(telegram_id)

    if not orders:
        text = "📦 У вас пока нет заявок."
    else:
        lines = ["📦 <b>Ваши последние заявки</b>\n"]
        for order in orders:
            order_id, fuel_type, liters, total, city, status, created_at = order
            lines.append(
                f"№{order_id} — {fuel_type}, {liters} л, {total} ₽\n"
   #             f"Город/район: {city}\n"
                f"Статус: {status}\n"
                f"Дата: {created_at}\n"
            )
        text = "\n".join(lines)

    await callback.message.edit_text(text, reply_markup=main_menu())
    await callback.answer()


@router.callback_query(F.data.startswith("fuel:"))
async def choose_fuel(callback: CallbackQuery, state: FSMContext) -> None:
    fuel_type = callback.data.split(":", 1)[1]
    await state.update_data(fuel_type=fuel_type)
    await state.set_state(OrderState.choosing_volume)

    await callback.message.edit_text(
        f"Вы выбрали <b>{fuel_type}</b>.\n\n"
        "Теперь выберите объём:",
        reply_markup=volume_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("volume:"))
async def choose_volume(callback: CallbackQuery, state: FSMContext) -> None:
    value = callback.data.split(":", 1)[1]

    if value == "custom":
        await state.set_state(OrderState.entering_custom_volume)
        await callback.message.edit_text(
            "Введите нужный объём в литрах числом.\n\n"
            "Например: 35"
        )
        await callback.answer()
        return

    liters = int(value)
    await set_volume_and_ask_city(callback.message, state, liters)
    await callback.answer()


@router.message(OrderState.entering_custom_volume)
async def custom_volume(message: Message, state: FSMContext) -> None:
    text = message.text.strip() if message.text else ""

    if not text.isdigit():
        await message.answer("Введите объём числом. Например: 40")
        return

    liters = int(text)

    if liters <= 0:
        await message.answer("Объём должен быть больше 0.")
        return

    if liters > 10000:
        await message.answer("Слишком большой объём для заявки через бота. Введите меньшее число или свяжитесь с оператором.")
        return

    await set_volume_and_ask_city(message, state, liters)


async def set_volume_and_ask_city(message: Message, state: FSMContext, liters: int) -> None:
    data = await state.get_data()
    fuel_type = data["fuel_type"]
    price, total = calc_price(fuel_type, liters)

    await state.update_data(
        liters=liters,
        price_per_liter=price,
        total_amount=total,
    )
    await state.set_state(OrderState.entering_city)

    await message.answer(
        f"Объём: <b>{liters} л</b>\n"
        f"Предварительная сумма: <b>{total} ₽</b>\n\n"
        "Введите город или район, где вам удобно получить топливо:",
    )


@router.message(OrderState.entering_city)
async def enter_city(message: Message, state: FSMContext) -> None:
    city = message.text.strip() if message.text else ""

    if len(city) < 2:
        await message.answer("Введите город или район текстом.")
        return

    await state.update_data(city=city)
    await state.set_state(OrderState.entering_phone)

    await message.answer(
        "Теперь отправьте номер телефона для связи с оператором.",
        reply_markup=phone_keyboard(),
    )


@router.message(OrderState.entering_phone, F.contact)
async def enter_phone_contact(message: Message, state: FSMContext) -> None:
    phone = message.contact.phone_number
    await state.update_data(phone=phone)
    await show_confirmation(message, state)


@router.message(OrderState.entering_phone)
async def enter_phone_text(message: Message, state: FSMContext) -> None:
    phone = message.text.strip() if message.text else ""

    if phone == "Ввести номер вручную":
        await message.answer("Введите номер телефона текстом. Например: +7 900 000-00-00")
        return

    if len(phone) < 6:
        await message.answer("Похоже, номер слишком короткий. Введите номер телефона ещё раз.")
        return

    await state.update_data(phone=phone)
    await show_confirmation(message, state)


async def show_confirmation(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.set_state(OrderState.confirming)

    text = (
        "Проверьте заявку:\n\n"
        f"Топливо: <b>{data['fuel_type']}</b>\n"
        f"Объём: <b>{data['liters']} л</b>\n"
        f"Цена: <b>{data['price_per_liter']} ₽/л</b>\n"
        f"Сумма: <b>{data['total_amount']} ₽</b>\n"
  #      f"Город/район: <b>{data['city']}</b>\n"
        f"Телефон: <b>{data['phone']}</b>\n\n"
        "Цена предварительная. Оператор подтвердит наличие и условия получения."
    )

    await message.answer(
        text,
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer(
        "Подтвердить заявку?",
        reply_markup=confirm_keyboard(),
    )


@router.callback_query(F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()

    if not data:
        await callback.message.answer("Заявка не найдена. Начните заново через /start")
        await callback.answer()
        return

    order_id = save_order(data, callback.message)

    username = callback.from_user.username
    user_link = f"@{username}" if username else f"id: {callback.from_user.id}"

    admin_text = (
        "🚨 <b>Новая заявка на топливо</b>\n\n"
        f"Заказ №{order_id}\n"
        f"Клиент: {user_link}\n"
        f"Топливо: <b>{data['fuel_type']}</b>\n"
        f"Объём: <b>{data['liters']} л</b>\n"
        f"Цена: <b>{data['price_per_liter']} ₽/л</b>\n"
        f"Сумма: <b>{data['total_amount']} ₽</b>\n"
   #     f"Город/район: <b>{data['city']}</b>\n"
        f"Телефон: <b>{data['phone']}</b>\n"
    )

    await bot.send_message(chat_id=ADMIN_CHAT_ID, text=admin_text)

    await state.clear()

    await callback.message.edit_text(
        f"✅ Заявка №{order_id} принята.\n\n"
        "Оператор свяжется с вами для подтверждения цены, наличия и способа получения.",
        reply_markup=main_menu(),
    )
    await callback.answer("Заявка отправлена")


@router.callback_query(F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "Заявка отменена.",
        reply_markup=main_menu(),
    )
    await callback.answer()


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    init_db()

    bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode="HTML")
)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
