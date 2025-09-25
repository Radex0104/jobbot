import json
import os
from aiogram import Bot, Dispatcher
from aiogram import types, Router, F
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from handlers.admins_handlers import ADMIN_IDS
DB_FILE = "users_db.json"

TOKEN = "8173830877:AAHSaXK1ca4lHERdndU2nmH3_deXpMvgqig"
bot = Bot(token=TOKEN)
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

# Создаем маршрутизатор для пользователей
router = Router()

# Обработка нажатия "📝 Зарегистрироваться"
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


@router.callback_query(F.data.startswith("take_order"))
async def take_order(callback: types.CallbackQuery, state: FSMContext):
    db = load_db()
    order_number = callback.data.split('_')[2]  # Извлекаем номер заказа
    print(order_number)
    user_id = str(callback.from_user.id)
    data = db.get(user_id)

    # Загружаем базу данных

    message_ids = db.get(order_number)  # Получаем message_ids для данного заказа
    print(message_ids)
    # Убираем кнопку у всех пользователей
    for uid in db.keys():
        try:
            # Получаем ID сообщения для текущего пользователя
            message_id = message_ids.get(uid)
            if message_id:
                print(message_id)
                await bot.edit_message_reply_markup(
                    chat_id=uid,
                    message_id=message_id,
                    reply_markup=None
                )
        except Exception as e:
            print(f"Ошибка редактирования сообщения для пользователя {uid}: {e}")

    # Сообщаем остальным, что заказ с этим номером уже взят
    for uid in db.keys():
        if uid != user_id:  # Не отправляем тому, кто взял
            try:
                await bot.send_message(uid, f"❌ Заказ №{order_number} взят другим пользователем.")
            except Exception as e:
                print(f"Ошибка отправки сообщения пользователю {uid}: {e}")

    text = (
        f"📞 Телефон: {data.get('phone', 'Не указано')}\n"
        f"📍 Возраст: {data.get('age', 'Не указано')}\n"
        f"👤 ФИО: {data.get('last_name', 'Не указано')} {data.get('first_name', 'Не указано')} {data.get('middle_name', 'Не указано')}"
    )
    # Отправляем админам информацию о том, кто взял заказ
    for adm in ADMIN_IDS:
        try:
            await bot.send_message(adm, f"✅ Заказ №{order_number} взят пользователем с ID: {user_id}\n{text}")
        except Exception as e:
            print(f"Ошибка отправки сообщения администратору {adm}: {e}")

    # Подтверждаем пользователю, что он взял заказ
    await callback.message.answer(f"✅ Вы успешно взяли заказ №{order_number}.")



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