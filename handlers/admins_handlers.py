import json
import os
from aiogram import types, Router, F
from aiogram import Bot
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

router = Router()
DB_FILE = "users_db.json"
ADMIN_IDS = {1996985814, }
TOKEN = "8173830877:AAHSaXK1ca4lHERdndU2nmH3_deXpMvgqig"
bot = Bot(token=TOKEN)


def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as file:
        json.dump(db, file, indent=4, ensure_ascii=False)


db = load_db()


# Определение состояний
class UserState(StatesGroup):
    phone = State()
    age = State()
    last_name = State()
    first_name = State()
    middle_name = State()
    confirm = State()
    edit_age = State()
    edit_fio = State()


class RequestState(StatesGroup):
    details = State()
    date_time = State()
    people_count = State()
    location = State()
    confirm_request = State()


@router.message(lambda msg: msg.text == "📝 Зарегистрироваться")
async def register_user(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id in db:
        keyboard = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="🗑 Удалить данные.")]],
            resize_keyboard=True
        )
        await message.answer("Вы уже зарегистрированы! ✅", reply_markup=keyboard)
        return

    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📞 Отправить номер", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await message.answer("Привет! Отправьте ваш номер телефона:", reply_markup=keyboard)
    await state.set_state(UserState.phone)


@router.message(lambda msg: msg.text == "📌 Ввести заявку")
async def start_request(message: types.Message, state: FSMContext):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Назад", callback_data="cancel_enter")]
        ]
    )
    msg = await message.answer("Введите дату и время заявки (например, 12.02.2025 15:30):", reply_markup=keyboard)
    await state.set_state(RequestState.date_time)
    await state.update_data(first_message_id=msg.message_id)


@router.callback_query(F.data == "cancel_enter")
async def cancel_request(callback: types.CallbackQuery, state: FSMContext):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Зарегистрироваться")],
            [KeyboardButton(text="📌 Ввести заявку")]
        ],
        resize_keyboard=True
    )
    await callback.message.delete()
    await callback.message.answer("Выберите действие:", reply_markup=keyboard)

    await state.clear()


@router.message(RequestState.date_time)
async def get_date_time(message: types.Message, state: FSMContext):
    await state.update_data(date_time=message.text)
    await message.answer("Введите количество человек:")
    await state.set_state(RequestState.people_count)


@router.message(RequestState.people_count)
async def get_people_count(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Ошибка! Введите число.")
        return
    await state.update_data(people_count=message.text)
    await message.answer("Введите адрес:")
    await state.set_state(RequestState.location)


@router.message(RequestState.location)
async def get_location(message: types.Message, state: FSMContext):
    await state.update_data(location=message.text)
    await message.answer("Напишите подробности:")
    await state.set_state(RequestState.details)


@router.message(RequestState.details)
async def get_details(message: types.Message, state: FSMContext):
    await state.update_data(details=message.text)
    data = await state.get_data()

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_request")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_request")]
        ]
    )

    # Retrieve the first message ID from the state
    first_message_id = data.get('first_message_id')

    # Delete the first message if it exists
    if first_message_id:
        try:
            await bot.edit_message_reply_markup(
                chat_id=message.chat.id, message_id=first_message_id,
                reply_markup=None
            )
        except:
            pass

    text = (f"Подтвердите данные заявки:\n\n"
            f"📅 Дата и время: {data['date_time']}\n"
            f"👥 Количество человек: {data['people_count']}\n"
            f"📍 Место: {data['location']}\n"
            f"Подробности: {data['details']}"
            )

    await message.answer(text, reply_markup=keyboard)
    await state.set_state(RequestState.confirm_request)


# Переменная для хранения последнего использованного номера
last_order_number = 2025


# Функция для генерации уникального номера
def generate_order_number():
    global last_order_number
    last_order_number += 1
    if last_order_number > 9999:
        last_order_number = 1000  # Сбрасываем счетчик после 9999
    return f"{last_order_number:04d}"


@router.callback_query(F.data == "confirm_request")
async def confirm_request(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    order_number = generate_order_number()  # Генерируем номер для заказа
    text = (f"🔔 Новая заявка №{order_number}:\n\n"
            f"📅 Дата и время: {data['date_time']}\n"
            f"👥 Количество человек: {data['people_count']}\n"
            f"📍 Место: {data['location']}\n"
            f"Подробности: {data['details']}")

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Взять заказ", callback_data=f"take_order_{order_number}")],
    ])

    # Загружаем базу данных
    db = load_db()
    message_ids = {}

    for user_id in db.keys():
        try:
            message = await bot.send_message(user_id, text, reply_markup=keyboard)
            message_ids[user_id] = message.message_id  # Сохраняем ID сообщения по user_id
        except Exception as e:
            print(f"Ошибка отправки сообщения пользователю {user_id}: {e}")

    # Сохраняем номер заказа и message_ids в базе данных
    db[order_number] = message_ids
    save_db(db)  # Сохраняем обновленную базу

    await state.clear()
    await callback.answer("✅ Заявка отправлена всем пользователям.", show_alert=False)
    await callback.message.delete()


@router.callback_query(F.data == "cancel_request")
async def cancel_request(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    text = (f"Заявка:\n\n"
            f"📅 Дата и время: {data['date_time']}\n"
            f"👥 Количество человек: {data['people_count']}\n"
            f"📍 Место: {data['location']}\n"
            f"Подробности: {data['details']}"
            )
    await callback.message.edit_text(text)
    await callback.message.answer(f"❌ Заявка отменена.")
    await state.clear()
