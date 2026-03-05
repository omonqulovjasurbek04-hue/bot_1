import random
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardRemove

from data import get_subjects, get_questions
from keyboards import main_menu, subjects_keyboard, options_keyboard

router = Router()


# ==================== STATES ====================
class QuizState(StatesGroup):
    choosing_subject = State()
    in_quiz = State()


# ==================== START ====================
@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🎓 *Quiz Bot*ga xush kelibsiz!\n\n"
        "Turli fanlardan test ishlash uchun quyidagi menyudan foydalaning.",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )


# ==================== MA'LUMOT ====================
@router.message(F.text == "ℹ️ Ma'lumot")
async def cmd_info(message: types.Message):
    subjects = get_subjects()
    await message.answer(
        "🤖 *Quiz Bot haqida*\n\n"
        f"📚 Mavjud fanlar: {', '.join(subjects)}\n"
        "❓ Har bir testda *5 ta random savol* beriladi\n"
        "✅ Har savoldan keyin to'g'ri/noto'g'ri ko'rsatiladi\n"
        "📊 Test oxirida natijangiz chiqadi",
        parse_mode="Markdown"
    )


# ==================== FAN TANLASH ====================
@router.message(F.text == "📚 Testni boshlash")
async def choose_subject(message: types.Message, state: FSMContext):
    await state.set_state(QuizState.choosing_subject)
    await message.answer("📖 Qaysi fandan test ishlaysiz?", reply_markup=subjects_keyboard())


@router.message(QuizState.choosing_subject, F.text == "🔙 Orqaga")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🏠 Asosiy menyu", reply_markup=main_menu())


@router.message(QuizState.choosing_subject)
async def start_quiz(message: types.Message, state: FSMContext):
    subjects = get_subjects()
    if message.text not in subjects:
        return
        
    subject = message.text
    available = get_questions(subject)

    if not available:
        await message.answer(
            f"❌ *{subject}* fanida hali savollar yo'q!\n\n"
            "Admin tez orada qo'shadi 😊",
            parse_mode="Markdown",
            reply_markup=main_menu()
        )
        await state.clear()
        return

    selected = random.sample(available, min(5, len(available)))
    await state.set_state(QuizState.in_quiz)
    await state.update_data(
        questions=selected,
        current=0,
        correct=0,
        subject=subject
    )
    
    await message.answer(
        f"🚀 *{subject}* fanidan test boshlandi! Omad!",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove()
    )
    await send_question(message, state)


# ==================== SAVOL YUBORISH ====================
async def send_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    q = data["questions"][data["current"]]
    idx = data["current"]
    total = len(data["questions"])

    # Asl to'g'ri javob matnini aniqlab olish
    original_options = q["options"]
    correct_letter = q.get("answer", "A") 
    correct_text_index = ord(correct_letter) - ord("A")
    correct_text = original_options[correct_text_index]

    # Variantlarni aralashtirish
    shuffled_options = original_options.copy()
    random.shuffle(shuffled_options)

    # Aralash variantlar ichidan to'g'ri javobni yangi harfini topish
    new_correct_index = shuffled_options.index(correct_text)
    new_correct_letter = chr(ord("A") + new_correct_index)

    # State ga joriy savolning yangi to'g'ri harfini yozib qo'yamiz
    await state.update_data(current_correct_letter=new_correct_letter, current_shuffled_options=shuffled_options)

    await message.answer(
        f"📝 *{data['subject']}* — Savol {idx + 1}/{total}\n\n"
        f"{q['question']} ❓",
        parse_mode="Markdown",
        reply_markup=options_keyboard(shuffled_options)
    )


# ==================== JAVOB QABUL QILISH ====================
@router.callback_query(QuizState.in_quiz, F.data.startswith("ans_"))
async def handle_answer(callback: types.CallbackQuery, state: FSMContext):
    user_ans = callback.data.split("_")[1]  # A / B / C / D
    data = await state.get_data()
    questions = data["questions"]
    idx = data["current"]
    correct_count = data["correct"]
    
    current_correct_letter = data.get("current_correct_letter", "A")
    current_shuffled_options = data.get("current_shuffled_options", [])

    # Javobni tekshirish
    if user_ans == current_correct_letter:
        correct_count += 1
        await callback.answer("🎉 Tabriklaymiz! To'g'ri javob!", show_alert=False)
    else:
        await callback.answer("❌ Afsus! Noto'g'ri javob!", show_alert=False)

    # Inline tugmalarni ✅/❌ belgilar bilan yangilash
    letters = ["A", "B", "C", "D"]
    new_keyboard = []
    for i, opt in enumerate(current_shuffled_options):
        letter = letters[i]
        if letter == current_correct_letter:
            btn_text = f"✅ {letter}) {opt}"
        elif letter == user_ans and user_ans != current_correct_letter:
            btn_text = f"❌ {letter}) {opt}"
        else:
            btn_text = f"    {letter}) {opt}"
        new_keyboard.append([
            types.InlineKeyboardButton(text=btn_text, callback_data="none")
        ])

    await callback.message.edit_reply_markup(
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=new_keyboard)
    )

    # 1.5 soniya kutib, eski savol xabarini o'chiramiz
    import asyncio
    await asyncio.sleep(1.5)
    
    try:
        await callback.message.delete()
    except Exception:
        pass

    # Keyingi savolga o'tish
    next_idx = idx + 1
    if next_idx < len(questions):
        await state.update_data(current=next_idx, correct=correct_count)
        await send_question(callback.message, state)
    else:
        await show_result(callback.message, state, correct_count, len(questions), data["subject"])


# ==================== NATIJA ====================
async def show_result(message: types.Message, state: FSMContext, correct: int, total: int, subject: str):
    percent = round(correct / total * 100)

    if percent >= 80:
        emoji = "🏆"
        comment = "🎉 Ajoyib natija! Zo'rsiz!"
    elif percent >= 60:
        emoji = "👍"
        comment = "Yaxshi natija! Davom eting!"
    elif percent >= 40:
        emoji = "😐"
        comment = "O'rtacha natija. Ko'proq o'qing!"
    else:
        emoji = "😔"
        comment = "📖 Ko'proq o'qish kerak!"

    await message.answer(
        f"{emoji} *Test yakunlandi!*\n\n"
        f"📚 Fan: *{subject}*\n"
        f"✅ To'g'ri javoblar: *{correct}/{total}*\n"
        f"📊 Natija: *{percent}%*\n\n"
        f"{comment}",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )
    await state.clear()
