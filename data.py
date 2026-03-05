import json
import os

# ==================== FAYL NOMLARI ====================
DB_FILE = "data.json"        # Savollar
ADMIN_FILE = "admins.json"  # Admin sessiyalari

# ==============================================================
#                     DATA (savollar)
# ==============================================================

def load_db() -> dict:
    """data.json ni o'qiydi. Yo'q bo'lsa yangi yaratadi."""
    if not os.path.exists(DB_FILE):
        default = {"questions": {
            "Matematika": [],
            "Fizika": [],
            "Kimyo": [],
            "Biologiya": [],
            "Tarix": [],
            "Ingliz tili": []
        }}
        save_db(default)
        return default
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def get_subjects() -> list:
    """Fayldan fanlar ro'yxatini yuklaydi."""
    db = load_db()
    return list(db["questions"].keys())

def save_db(data: dict):
    """data.json ga yozadi."""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_questions(subject: str) -> list:
    """Berilgan fanning barcha savollarini qaytaradi."""
    db = load_db()
    return db["questions"].get(subject, [])


# ==============================================================
#                  ADMIN SESSIYA (user_id saqlash)
# ==============================================================

def load_admins() -> list:
    """admins.json dan admin user_id larini o'qiydi."""
    if not os.path.exists(ADMIN_FILE):
        return []
    with open(ADMIN_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_admin(user_id: int):
    """user_id ni admins.json ga qo'shadi (bir marta)."""
    admins = load_admins()
    if user_id not in admins:
        admins.append(user_id)
        with open(ADMIN_FILE, "w", encoding="utf-8") as f:
            json.dump(admins, f)

def is_admin(user_id: int) -> bool:
    """user_id admin ro'yxatida bormi?"""
    return user_id in load_admins()
