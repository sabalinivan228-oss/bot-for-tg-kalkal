import asyncio
import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage

# ================== CONFIG ==================
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

# ================== FSM ==================
class UserData(StatesGroup):
    gender = State()
    age = State()
    weight = State()
    height = State()
    activity = State()
    goal = State()  # Цель (форма, набор массы, похудение)

# ================== LOGIC ==================
def calculate_bmr(gender: str, weight: float, height: float, age: int) -> float:
    if gender == "женщина":
        return 10 * weight + 6.25 * height - 5 * age - 161
    return 10 * weight + 6.25 * height - 5 * age + 5


ACTIVITY_MULTIPLIERS = {
    "сидячий": 1.2,
    "легкая активность": 1.375,
    "умеренная активность": 1.55,
    "высокая активность": 1.725,
    "очень высокая активность": 1.9,
}

GOAL_ADJUSTMENTS = {  # Корректировка нормы калорий в зависимости от целей
    "поддержание формы": 1.0,
    "набор массы": 1.15,  # Превышение калорий (+15%)
    "сброс веса": 0.85,  # Уменьшение калорий (-15%)
}

# ================== KEYBOARDS ==================
gender_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="мужчина"), KeyboardButton(text="женщина")]],
    resize_keyboard=True
)

activity_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text=key)] for key in ACTIVITY_MULTIPLIERS.keys()],
    resize_keyboard=True
)

goal_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="поддержание формы"),
            KeyboardButton(text="набор массы"),
            KeyboardButton(text="сброс веса")
        ]
    ],
    resize_keyboard=True
)

calculate_again_button = KeyboardButton(text="Рассчитать заново")
calculate_again_kb = ReplyKeyboardMarkup(keyboard=[[calculate_again_button]], resize_keyboard=True)

# ================== BOT ==================
bot = Bot(BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ================== HANDLERS ==================
@dp.message(Command("start"))
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я рассчитываю твою суточную норму калорий 🍎\n\n"
        "Выбери свой пол:",
        reply_markup=gender_kb
    )
    await state.set_state(UserData.gender)


@dp.message(UserData.gender)
async def gender_handler(message: Message, state: FSMContext):
    if message.text not in ("мужчина", "женщина"):
        await message.answer("Выбери вариант кнопкой 👇")
        return

    await state.update_data(gender=message.text)
    await message.answer("Введи возраст (лет):", reply_markup=None)
    await state.set_state(UserData.age)


@dp.message(UserData.age)
async def age_handler(message: Message, state: FSMContext):
    if not message.text.isdigit() or not (1 <= int(message.text) <= 120):
        await message.answer("Введите корректный возраст (1–120)")
        return

    await state.update_data(age=int(message.text))
    await message.answer("Введи вес (кг):")
    await state.set_state(UserData.weight)


@dp.message(UserData.weight)
async def weight_handler(message: Message, state: FSMContext):
    try:
        weight = float(message.text.replace(",", "."))
        if not 20 <= weight <= 500:
            raise ValueError
    except ValueError:
        await message.answer("Введите корректный вес")
        return

    await state.update_data(weight=weight)
    await message.answer("Введи рост (см):")
    await state.set_state(UserData.height)


@dp.message(UserData.height)
async def height_handler(message: Message, state: FSMContext):
    try:
        height = float(message.text)
        if not 100 <= height <= 250:
            raise ValueError
    except ValueError:
        await message.answer("Введите корректный рост")
        return

    await state.update_data(height=height)
    await message.answer(
        "Выбери уровень активности:",
        reply_markup=activity_kb
    )
    await state.set_state(UserData.activity)


@dp.message(UserData.activity)
async def activity_handler(message: Message, state: FSMContext):
    if message.text not in ACTIVITY_MULTIPLIERS:
        await message.answer("Выбери вариант кнопкой 👇")
        return

    await state.update_data(activity=message.text)
    await message.answer(
        "Выбери цель:",
        reply_markup=goal_kb
    )
    await state.set_state(UserData.goal)


@dp.message(UserData.goal)
async def goal_handler(message: Message, state: FSMContext):
    if message.text not in GOAL_ADJUSTMENTS:
        await message.answer("Выбери вариант кнопкой 👇")
        return

    data = await state.get_data()
    bmr = calculate_bmr(data["gender"], data["weight"], data["height"], data["age"])
    adjusted_calories = round(bmr * ACTIVITY_MULTIPLIERS[data["activity"]]) * GOAL_ADJUSTMENTS[message.text]

    await message.answer(
        f"🔥 Твоя норма калорий ({message.text}):\n\n"
        f"<b>{adjusted_calories:.0f} ккал / день</b>\n\n"
        "<i>Нажмите 'Рассчитать заново', чтобы изменить вводные данные.</i>",
        parse_mode="HTML",
        reply_markup=calculate_again_kb
    )

    await state.clear()


@dp.message(F.text.lower().startswith('рассчитать заново'))
async def restart_calculation(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🔄 Начинаем расчет заново!\n\n"
        "Выбери свой пол:",
        reply_markup=gender_kb
    )
    await state.set_state(UserData.gender)


# ================== RUN ==================
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())