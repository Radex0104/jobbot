import logging
import asyncio
import json
import os
from aiogram import types
from aiogram.filters import Command
from aiogram import Bot, Dispatcher
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from handlers.user_handlers import router as user_router
from handlers.admins_handlers import router as admin_router

TOKEN = "8173830877:AAHSaXK1ca4lHERdndU2nmH3_deXpMvgqig"  # Ваш токен
ADMIN_IDS = {1996985814, }  # Ваши ID администраторов

logging.basicConfig(level=logging.INFO)

DB_FILE = "users_db.json"

class UserState(StatesGroup):
    phone = State()
    age = State()
    last_name = State()
    first_name = State()
    middle_name = State()
    confirm = State()
    edit_age = State()
    edit_fio = State()

# Загрузка и сохранение базы данных
def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as file:
        json.dump(db, file, indent=4, ensure_ascii=False)

db = load_db()

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

dp.include_router(user_router)
dp.include_router(admin_router)


@admin_router.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id in ADMIN_IDS:
        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="📝 Зарегистрироваться")],
                [KeyboardButton(text="📌 Ввести заявку")]
            ],
            resize_keyboard=True
        )
        await message.answer("Добро пожаловать, админ! Выберите действие:", reply_markup=keyboard)
    else:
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

@admin_router.message(lambda msg: msg.text == "Найти пользователя")
async def show_user_data(message: types.Message, user_id: str):
    if user_id not in db:
        await message.answer("Ошибка! Данные пользователя не найдены.")
        return

    data = db[user_id]

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏ Изменить возраст", callback_data="edit_age")],
            [InlineKeyboardButton(text="✏ Изменить ФИО", callback_data="edit_fio")]
        ]
    )

    text = (
        f"📞 Телефон: {data.get('phone', 'Не указано')}\n"
        f"📍 Возраст: {data.get('age', 'Не указано')}\n"
        f"👤 ФИО: {data.get('last_name', 'Не указано')} {data.get('first_name', 'Не указано')} {data.get('middle_name', 'Не указано')}"
    )

    await message.answer(text, reply_markup=keyboard)


async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())