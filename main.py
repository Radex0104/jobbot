import logging
import asyncio
import json
import random
import os
from aiogram import Bot, Dispatcher, types, Router, F
from aiogram.filters import Command
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = "8173830877:AAHSaXK1ca4lHERdndU2nmH3_deXpMvgqig"
DB_FILE = "users_db.json"
ADMIN_IDS = {1996985814, }

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()

dp.include_router(router)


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


# Команда /start
@router.message(Command("start"))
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

@router.message(lambda msg: msg.text == "Найти пользователя")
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
    # Store the ID of the first message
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
last_order_number = 1000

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

    for user_id in db.keys():
        try:
            await bot.send_message(user_id, text, reply_markup=keyboard)
        except:
            pass  # Игнорируем ошибки отправки

    # Сохраняем номер заказа в состоянии
    await state.update_data(order_number=order_number)

    await state.clear()
    await callback.answer("✅ Заявка отправлена всем пользователям.", show_alert=False)
    await callback.message.delete()


@router.callback_query(F.data.startswith("take_order"))
async def take_order(callback: types.CallbackQuery):
    order_number = callback.data.split('_')[2]  # Извлекаем номер заказа
    user_id = callback.from_user.id
    data = db.get(str(user_id))

    # Убираем кнопку у всех пользователей
    for uid in db.keys():
        try:
            await bot.edit_message_reply_markup(
                chat_id=uid,
                message_id=callback.message.message_id,
                reply_markup=None
            )
        except:
            pass  # Игнорируем ошибки, например, если сообщение удалено

    # Сообщаем остальным, что заказ с этим номером уже взят
    for uid in db.keys():
        if uid != user_id:  # Не отправляем тому, кто взял
            try:
                await bot.send_message(uid, f"❌ Заказ №{order_number} взят другим пользователем.")
            except:
                pass

    text = (
        f"📞 Телефон: {data.get('phone', 'Не указано')}\n"
        f"📍 Возраст: {data.get('age', 'Не указано')}\n"
        f"👤 ФИО: {data.get('last_name', 'Не указано')} {data.get('first_name', 'Не указано')} {data.get('middle_name', 'Не указано')}"
    )
    # Отправляем админам информацию о том, кто взял заказ
    for adm in ADMIN_IDS:
        try:
            await bot.send_message(adm, f"✅ Заказ №{order_number} взят пользователем с ID: {user_id}\n{text}")
        except:
            pass

    # Подтверждаем пользователю, что он взял заказ
    await callback.message.answer(f"✅ Вы успешно взяли заказ №{order_number}.")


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


# Команда для удаления данных
@router.message(lambda message: message.text == "🗑 Удалить данные.")
async def delete_data(message: types.Message):
    user_id = str(message.from_user.id)
    if user_id in db:
        del db[user_id]
        save_db(db)
        await message.answer("Ваши данные удалены. Вы можете зарегистрироваться заново, отправив команду /start.")
    else:
        await message.answer("У вас нет сохраненных данных.")

# Обработка номера телефона
@router.message(lambda msg: msg.contact, UserState.phone)
async def get_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await message.answer("Введите ваш возраст:", reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(UserState.age)


# Обработка возраста
@router.message(UserState.age)
async def get_age(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Ошибка! Возраст должен содержать только цифры.")
        return
    await state.update_data(age=message.text)
    await message.answer("Введите вашу фамилию:")
    await state.set_state(UserState.last_name)


# Обработка фамилии
@router.message(UserState.last_name)
async def get_last_name(message: types.Message, state: FSMContext):
    if not message.text.isalpha():
        await message.answer("Ошибка! Фамилия должна содержать только буквы.")
        return
    await state.update_data(last_name=message.text)
    await message.answer("Введите ваше имя:")
    await state.set_state(UserState.first_name)


# Обработка имени
@router.message(UserState.first_name)
async def get_first_name(message: types.Message, state: FSMContext):
    if not message.text.isalpha():
        await message.answer("Ошибка! Имя должно содержать только буквы.")
        return
    await state.update_data(first_name=message.text)
    await message.answer("Введите ваше отчество:")
    await state.set_state(UserState.middle_name)


# Обработка отчества
@router.message(UserState.middle_name)
async def get_middle_name(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if not message.text.isalpha():
        await message.answer("Ошибка! Отчество должно содержать только буквы.")
        return
    await state.update_data(middle_name=message.text)
    data = await state.get_data()

    # Обновляем только ФИО
    data["last_name"] = (await state.get_data()).get("last_name", "")
    data["first_name"] = (await state.get_data()).get("first_name", "")
    data["middle_name"] = message.text  # Отчество только что введено

    # Сохраняем обновленные данные
    db[user_id] = data
    save_db(db)
    await confirm_data(message, state, data)


# Функция подтверждения данных (с инлайн-кнопками)
async def confirm_data(message: types.Message, state: FSMContext, data):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm")],
            [InlineKeyboardButton(text="✏ Изменить возраст", callback_data="edit_age")],
            [InlineKeyboardButton(text="✏ Изменить ФИО", callback_data="edit_fio")]
        ]
    )

    text = (
        f"Проверьте введенные данные:\n\n"
        f"📞 Телефон: {data.get('phone', 'Не указано')}\n"
        f"📍 Возраст: {data.get('age', 'Не указано')}\n"
        f"👤 ФИО: {data.get('last_name', 'Не указано')} {data.get('first_name', '')} {data.get('middle_name', '')}"
    )

    await message.answer(text, reply_markup=keyboard)
    await state.set_state(UserState.confirm)



# Обработка нажатия "✅ Подтвердить"
@router.callback_query(F.data == "confirm")
async def confirm_callback(callback: types.CallbackQuery, state: FSMContext):
    user_id = str(callback.from_user.id)
    data = await state.get_data()

    db[user_id] = data
    save_db(db)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Изменить данные")], [KeyboardButton(text="Удалить данные")]],
        resize_keyboard=True,
    )
    await callback.message.delete()
    await callback.message.answer("✅ Данные подтверждены и сохранены!", reply_markup=keyboard)
    await state.clear()

@router.message(lambda message: message.text == "Удалить данные")
async def delete_data(message: types.Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Да", callback_data="yes_delete")],
            [InlineKeyboardButton(text="Нет", callback_data="no_delete")]
        ]
    )
    await message.answer("Вы точно хотите удалить данные?", reply_markup=keyboard)

@router.callback_query(lambda call: call.data == "yes_delete")
async def confirm_deletion(call: types.CallbackQuery):
    user_id = str(call.from_user.id)
    message = call.message
    if user_id in db:
        del db[user_id]
        save_db(db)
        await message.delete()
        await message.answer("Ваши данные удалены. Вы можете зарегистрироваться заново, отправив команду /start.")
    else:
        await call.answer("У вас нет сохраненных данных.")
        await message.answer("Отправьте команду /start.")

@router.callback_query(lambda call: call.data == "no_delete")
async def cancel_deletion(call: types.CallbackQuery):
    # Здесь можно добавить логику отмены удаления
    await call.message.delete()



@router.message(lambda message: message.text == "Изменить данные")
async def change_data(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    db_data = db.get(user_id, {})  # Загружаем из базы, если есть
    await state.update_data(**db_data)  # Добавляем данные в state
    data = await state.get_data()
    await confirm_data(message, state, data)
    await state.set_state(UserState.confirm)

# Обработка изменения возраста
@router.callback_query(F.data == "edit_age")
async def edit_age_callback(callback: types.CallbackQuery, state: FSMContext):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_confirm")]]
    )
    await callback.message.edit_text("Введите новый возраст:", reply_markup=keyboard)
    await state.set_state(UserState.edit_age)


@router.message(UserState.edit_age)
async def get_new_age(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)

    if not message.text.isdigit():
        await message.answer("Ошибка! Возраст должен содержать только цифры.")
        return
    # Получаем текущие данные пользователя
    data = db.get(user_id, {})  # Если данных нет, создаем пустой словарь
    data["age"] = message.text
    await state.update_data(age=message.text)
    db[user_id] = data
    save_db(db)  # Сохраняем изменения в файл/БД
    await confirm_data(message, state, data)


# Обработка изменения ФИО
@router.callback_query(F.data == "edit_fio")
async def edit_fio_callback(callback: types.CallbackQuery, state: FSMContext):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_confirm")]]
    )
    await callback.message.edit_text("Введите вашу фамилию:", reply_markup=keyboard)
    await state.set_state(UserState.edit_fio)


@router.message(UserState.edit_fio)
async def get_new_fio(message: types.Message, state: FSMContext):
    if not message.text.isalpha():
        await message.answer("Ошибка! ФИО должны содержать только буквы.")
        return
    await state.update_data(last_name=message.text)
    await message.answer("Введите ваше имя:")
    await state.set_state(UserState.first_name)


# Обработка нажатия "🔙 Назад"
@router.callback_query(F.data == "back_to_confirm")
async def back_to_confirm_callback(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await callback.message.delete()  # Удаляем сообщение о вводе
    await confirm_data(callback.message, state, data)  # Обновляем подтверждение



# Запуск бота
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())