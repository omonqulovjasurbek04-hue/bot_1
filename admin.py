import json
import os
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

from data import get_subjects, load_db, save_db, is_admin, save_admin

router = Router()

ADMIN_PASSWORD = "123456789"


# ==================== ADMIN STATES ====================
class AdminState(StatesGroup):
    entering_password = State()      # Parol kiritish
    main_menu = State()              # Admin asosiy menyu
    choosing_subject = State()       # Fan tanlash (savol qo'shish uchun)
    entering_question = State()      # Savol matni
    entering_option_a = State()      # A variant
    entering_option_b = State()      # B variant
    entering_option_c = State()      # C variant
    entering_option_d = State()      # D variant
    entering_answer = State()        # To'g'ri javob (A/B/C/D)
    confirm_more = State()           # Yana savol qo'shish?

    # --- O'zgartirish uchun ---
    choosing_subject_edit = State()  # O'zgartirish uchun fan tanlash
    choosing_question_index = State()# Nechanchi savolni o'zgartirish


# ==================== ADMIN KLAVIATURALARI ====================
def admin_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Savol qo'shish"), KeyboardButton(text="✏️ Savolni o'zgartirish")],
            [KeyboardButton(text="📋 Savollar soni")],
            [KeyboardButton(text="🚪 Admin paneldan chiqish")],
        ],
        resize_keyboard=True
    )


def subject_choose_keyboard() -> ReplyKeyboardMarkup:
    subjects = get_subjects()
    buttons = [[KeyboardButton(text=s)] for s in subjects]
    buttons.append([KeyboardButton(text="🔙 Orqaga")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def answer_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="A"), KeyboardButton(text="B")],
            [KeyboardButton(text="C"), KeyboardButton(text="D")],
        ],
        resize_keyboard=True
    )


def more_question_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Ha, yana qo'shish")],
            [KeyboardButton(text="🔙 Admin menyusiga qaytish")],
        ],
        resize_keyboard=True
    )


# ==================== /ADMIN VA /LOGIN BUYRUG'I ====================
@router.message(Command("admin", "login"))
async def cmd_admin(message: types.Message, state: FSMContext):
    await state.clear()

    # Agar oldin parol kiritgan bo'lsa — to'g'ridan-to'g'ri admin menyu
    if is_admin(message.from_user.id):
        await state.set_state(AdminState.main_menu)
        await message.answer(
            "✅ *Admin paneliga xush kelibsiz!*\n"
            "Siz allaqachon tizimga kirgansiz 👋",
            parse_mode="Markdown",
            reply_markup=admin_main_keyboard()
        )
        return

    # Yangi foydalanuvchi — parol so'rash
    await state.set_state(AdminState.entering_password)
    await message.answer(
        "🔐 *Admin paneliga xush kelibsiz!*\n\n"
        "Kirish uchun parolni yuboring:",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove()
    )


# ==================== PAROL TEKSHIRISH ====================
@router.message(AdminState.entering_password)
async def check_password(message: types.Message, state: FSMContext):
    if message.text == ADMIN_PASSWORD:
        # Parol to'g'ri — user_id ni saqlaymiz
        save_admin(message.from_user.id)
        await state.set_state(AdminState.main_menu)
        await message.answer(
            "✅ *Muvaffaqiyatli kirildi!*\n\n"
            "Admin paneliga xush kelibsiz 👋\n"
            "_Keyingi safar /login yozganingizda parol so'ralmaydi._",
            parse_mode="Markdown",
            reply_markup=admin_main_keyboard()
        )
    else:
        await message.answer(
            "❌ *Noto'g'ri parol!*\n\n"
            "Qaytadan urinib ko'ring:",
            parse_mode="Markdown"
        )


# ==================== ADMIN MENYUDAN CHIQISH ====================
@router.message(AdminState.main_menu, F.text == "🚪 Admin paneldan chiqish")
async def admin_logout(message: types.Message, state: FSMContext):
    await state.clear()
    from keyboards import main_menu
    await message.answer(
        "👋 Admin paneldan chiqildi.\nOddiy menyu ochildi.",
        reply_markup=main_menu()
    )


# ==================== SAVOLLAR SONI ====================
@router.message(AdminState.main_menu, F.text == "📋 Savollar soni")
async def show_stats(message: types.Message, state: FSMContext):
    db = load_db()
    lines = ["📊 *Har bir fandagi savollar soni:*\n"]
    for subject, questions in db["questions"].items():
        lines.append(f"📚 {subject}: *{len(questions)} ta*")
    await message.answer("\n".join(lines), parse_mode="Markdown")


# ==================== SAVOL QO'SHISH — FAN TANLASH ====================
@router.message(AdminState.main_menu, F.text == "➕ Savol qo'shish")
async def start_add_question(message: types.Message, state: FSMContext):
    await state.set_state(AdminState.choosing_subject)
    await state.update_data(added_count=0)
    await message.answer(
        "📖 Qaysi fanga savol qo'shmoqchisiz?",
        reply_markup=subject_choose_keyboard()
    )


@router.message(AdminState.choosing_subject, F.text == "🔙 Orqaga")
async def back_to_admin_menu(message: types.Message, state: FSMContext):
    await state.set_state(AdminState.main_menu)
    await message.answer("🏠 Admin menyu", reply_markup=admin_main_keyboard())


@router.message(AdminState.choosing_subject)
async def subject_chosen(message: types.Message, state: FSMContext):
    subjects = get_subjects()
    if message.text not in subjects:
        await message.answer("❗ Iltimos, ro'yxatdan fan tanlang.")
        return
    await state.update_data(current_subject=message.text)
    await state.set_state(AdminState.entering_question)
    await message.answer(
        f"✏️ *{message.text}* faniga savol matni yuboring:\n\n"
        "📌 *Namuna:*\n"
        "`2 + 2 = ?`\n\n"
        "⬆️ Yuqoridagi kabi savol matnini yuboring:",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove()
    )


# ==================== SAVOL MATNI ====================
@router.message(AdminState.entering_question)
async def enter_question(message: types.Message, state: FSMContext):
    await state.update_data(question=message.text)
    await state.set_state(AdminState.entering_option_a)
    await message.answer(
        "🔹 *A* variantini yuboring:\n"
        "📌 Namuna: `4` yoki `x = 4`",
        parse_mode="Markdown"
    )


# ==================== VARIANT A ====================
@router.message(AdminState.entering_option_a)
async def enter_option_a(message: types.Message, state: FSMContext):
    await state.update_data(option_a=message.text)
    await state.set_state(AdminState.entering_option_b)
    await message.answer(
        "🔹 *B* variantini yuboring:\n"
        "📌 Namuna: `8` yoki `x = -4`",
        parse_mode="Markdown"
    )


# ==================== VARIANT B ====================
@router.message(AdminState.entering_option_b)
async def enter_option_b(message: types.Message, state: FSMContext):
    await state.update_data(option_b=message.text)
    await state.set_state(AdminState.entering_option_c)
    await message.answer(
        "🔹 *C* variantini yuboring:\n"
        "📌 Namuna: `16` yoki `x = 2`",
        parse_mode="Markdown"
    )


# ==================== VARIANT C ====================
@router.message(AdminState.entering_option_c)
async def enter_option_c(message: types.Message, state: FSMContext):
    await state.update_data(option_c=message.text)
    await state.set_state(AdminState.entering_option_d)
    await message.answer(
        "🔹 *D* variantini yuboring:\n"
        "📌 Namuna: `0` yoki `Javob yo'q`",
        parse_mode="Markdown"
    )


# ==================== VARIANT D ====================
@router.message(AdminState.entering_option_d)
async def enter_option_d(message: types.Message, state: FSMContext):
    await state.update_data(option_d=message.text)
    await state.set_state(AdminState.entering_answer)
    data = await state.get_data()
    await message.answer(
        f"📝 *Savol:* {data['question']}\n\n"
        f"🔹 A) {data['option_a']}\n"
        f"🔹 B) {data['option_b']}\n"
        f"🔹 C) {data['option_c']}\n"
        f"🔹 D) {data['option_d']}\n\n"
        "✅ *To'g'ri javobni tanlang (A / B / C / D):*",
        parse_mode="Markdown",
        reply_markup=answer_keyboard()
    )


# ==================== TO'G'RI JAVOB & SAQLASH ====================
@router.message(AdminState.entering_answer)
async def enter_answer(message: types.Message, state: FSMContext):
    answer = message.text.strip().upper()
    if answer not in ["A", "B", "C", "D"]:
        await message.answer("❗ Faqat A, B, C yoki D yuboring!")
        return

    data = await state.get_data()
    subject = data["current_subject"]
    new_question = {
        "question": data["question"],
        "options": [data["option_a"], data["option_b"], data["option_c"], data["option_d"]],
        "answer": answer
    }

    # JSON ga saqlash yoki O'zgartirish
    db = load_db()
    edit_idx = data.get("edit_index")
    
    if edit_idx is not None:
        db["questions"][subject][int(edit_idx)] = new_question
        save_db(db)
        
        await state.set_state(AdminState.main_menu)
        await message.answer(
            f"✅ *Savol muvaffaqiyatli o'zgartirildi!*\n\n"
            f"📚 Fan: *{subject}*\n"
            f"📝 Yangi matni: {new_question['question']}\n\n"
            "Admin menyusiga qaytdingiz.",
            parse_mode="Markdown",
            reply_markup=admin_main_keyboard()
        )
        return
    else:
        db["questions"][subject].append(new_question)
        save_db(db)

    added_count = data.get("added_count", 0) + 1
    await state.update_data(added_count=added_count)

    if added_count < 5:
        # Yana savol qo'shishni taklif qil
        await state.set_state(AdminState.confirm_more)
        await message.answer(
            f"✅ *Savol muvaffaqiyatli qo'shildi!*\n\n"
            f"📚 Fan: *{subject}*\n"
            f"📝 Savol: {new_question['question']}\n"
            f"✔️ To'g'ri javob: *{answer}*\n\n"
            f"🔢 Qo'shilgan savollar: *{added_count}/5*\n\n"
            "Davom etasizmi?",
            parse_mode="Markdown",
            reply_markup=more_question_keyboard()
        )
    else:
        # 5 ta savol qo'shildi
        await state.set_state(AdminState.main_menu)
        await message.answer(
            f"🎉 *5 ta savol muvaffaqiyatli qo'shildi!*\n\n"
            f"📚 Fan: *{subject}*\n"
            "Admin menyusiga qaytdingiz.",
            parse_mode="Markdown",
            reply_markup=admin_main_keyboard()
        )


# ==================== YANA SAVOL QO'SHISH YOKI CHIQISH ====================
@router.message(AdminState.confirm_more, F.text == "✅ Ha, yana qo'shish")
async def add_another_question(message: types.Message, state: FSMContext):
    await state.set_state(AdminState.entering_question)
    data = await state.get_data()
    await message.answer(
        f"✏️ *{data['current_subject']}* faniga savol matni yuboring:\n\n"
        "📌 *Namuna:*\n"
        "`2 + 2 = ?`\n\n"
        "⬆️ Yuqoridagi kabi savol matnini yuboring:",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(AdminState.confirm_more, F.text == "🔙 Admin menyusiga qaytish")
async def back_to_menu_from_confirm(message: types.Message, state: FSMContext):
    await state.set_state(AdminState.main_menu)
    await message.answer(
        "🏠 Admin menyu",
        reply_markup=admin_main_keyboard()
    )


# ==================== SAVOL O'ZGARTIRISH ====================
@router.message(AdminState.main_menu, F.text == "✏️ Savolni o'zgartirish")
async def start_edit_question(message: types.Message, state: FSMContext):
    await state.set_state(AdminState.choosing_subject_edit)
    await message.answer(
        "📖 Qaysi fanning savolini o'zgartirmoqchisiz?",
        reply_markup=subject_choose_keyboard()
    )


@router.message(AdminState.choosing_subject_edit, F.text == "🔙 Orqaga")
async def back_from_edit(message: types.Message, state: FSMContext):
    await state.set_state(AdminState.main_menu)
    await message.answer("🏠 Admin menyu", reply_markup=admin_main_keyboard())


@router.message(AdminState.choosing_subject_edit)
async def subject_chosen_for_edit(message: types.Message, state: FSMContext):
    subjects = get_subjects()
    if message.text not in subjects:
        await message.answer("❗ Iltimos, ro'yxatdan fan tanlang.")
        return
        
    subject = message.text
    db = load_db()
    questions = db["questions"].get(subject, [])
    
    if not questions:
        await message.answer(f"❌ *{subject}* fanida hali savollar yo'q!", parse_mode="Markdown")
        return
        
    # Savollar ro'yxatini ko'rsatish
    lines = [f"📚 *{subject}* fanidagi savollar:\n"]
    for i, q in enumerate(questions):
        q_text = q['question'][:30] + "..." if len(q['question']) > 30 else q['question']
        lines.append(f"*{i+1}.* {q_text}")
        
    lines.append("\n✏️ O'zgartirmoqchi bo'lgan savolingizning **raqamini** yuboring (masalan: `1` yoki `3`):")
    
    await state.update_data(current_subject=subject)
    await state.set_state(AdminState.choosing_question_index)
    await message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=ReplyKeyboardRemove())


@router.message(AdminState.choosing_question_index)
async def question_index_chosen(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("❗ Iltimos, faqat raqam yuboring!")
        return
        
    idx = int(message.text) - 1
    data = await state.get_data()
    subject = data["current_subject"]
    
    db = load_db()
    questions = db["questions"].get(subject, [])
    
    if idx < 0 or idx >= len(questions):
        await message.answer(f"❌ Bunday raqamli savol yo'q! Iltimos, 1 dan {len(questions)} gacha son kiriting.")
        return
        
    old_q = questions[idx]
    
    # Yangilash rejimiga o'tish (edit_index ni saqlash)
    await state.update_data(edit_index=idx)
    await state.set_state(AdminState.entering_question)
    
    await message.answer(
        f"🔄 *Eski savol:* {old_q['question']}\n\n"
        f"✍️ Endi *YANGI savol matnini* yuboring:",
        parse_mode="Markdown"
    )
