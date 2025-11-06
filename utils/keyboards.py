"""
Keyboard layouts for bot navigation
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def get_main_menu_keyboard():
    """Main menu keyboard"""
    keyboard = [
        [InlineKeyboardButton("💰 Финансы", callback_data="menu_finances")],
        [InlineKeyboardButton("💡 Идеи", callback_data="menu_ideas")],
        [InlineKeyboardButton("👥 Контакты", callback_data="menu_contacts")],
        [InlineKeyboardButton("🤖 AI Ассистент", callback_data="menu_assistant")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_finances_keyboard():
    """Finances category keyboard"""
    keyboard = [
        [InlineKeyboardButton("💳 Личные", callback_data="finance_personal")],
        [InlineKeyboardButton("🇲🇾 EOA Malaysia", callback_data="finance_eoa_malaysia")],
        [InlineKeyboardButton("🇮🇩 EOA Indonesia", callback_data="finance_eoa_indonesia")],
        [InlineKeyboardButton("🇹🇭 EOA Thailand", callback_data="finance_eoa_thailand")],
        [InlineKeyboardButton("📊 Статистика", callback_data="finance_stats")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_main")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_personal_finance_keyboard():
    """Personal finances subcategories"""
    keyboard = [
        [InlineKeyboardButton("🍔 Еда", callback_data="finance_personal_food")],
        [InlineKeyboardButton("✈️ Путешествия", callback_data="finance_personal_travel")],
        [InlineKeyboardButton("🏠 Проживание", callback_data="finance_personal_housing")],
        [InlineKeyboardButton("🛍 Шоппинг", callback_data="finance_personal_shopping")],
        [InlineKeyboardButton("💊 Медицина", callback_data="finance_personal_medical")],
        [InlineKeyboardButton("📦 Другое", callback_data="finance_personal_other")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_finances")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_eoa_finance_keyboard(country: str):
    """EOA finances keyboard"""
    keyboard = [
        [InlineKeyboardButton("➕ Добавить трату", callback_data=f"add_eoa_{country}")],
        [InlineKeyboardButton("📋 Просмотр", callback_data=f"view_eoa_{country}")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_finances")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_ideas_keyboard():
    """Ideas category keyboard"""
    keyboard = [
        [InlineKeyboardButton("💭 Личные", callback_data="ideas_personal")],
        [InlineKeyboardButton("💼 Рабочие", callback_data="ideas_work")],
        [InlineKeyboardButton("📋 Все идеи", callback_data="ideas_view_all")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_main")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_ideas_action_keyboard(category: str):
    """Ideas action keyboard"""
    keyboard = [
        [InlineKeyboardButton("➕ Добавить идею", callback_data=f"add_idea_{category}")],
        [InlineKeyboardButton("📋 Просмотр", callback_data=f"view_ideas_{category}")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_ideas")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_contacts_keyboard():
    """Contacts category keyboard"""
    keyboard = [
        [InlineKeyboardButton("👤 Личные", callback_data="contacts_personal")],
        [InlineKeyboardButton("💼 Рабочие", callback_data="contacts_work")],
        [InlineKeyboardButton("📋 Все контакты", callback_data="contacts_view_all")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_main")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_contacts_action_keyboard(category: str):
    """Contacts action keyboard"""
    keyboard = [
        [InlineKeyboardButton("➕ Добавить контакт", callback_data=f"add_contact_{category}")],
        [InlineKeyboardButton("📋 Просмотр", callback_data=f"view_contacts_{category}")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_contacts")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_back_button(callback_data: str):
    """Generic back button"""
    keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data=callback_data)]]
    return InlineKeyboardMarkup(keyboard)


def get_cancel_keyboard():
    """Cancel operation keyboard"""
    keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="cancel")]]
    return InlineKeyboardMarkup(keyboard)


def get_assistant_keyboard():
    """AI Assistant keyboard"""
    keyboard = [
        [InlineKeyboardButton("💬 Задать вопрос", callback_data="assistant_ask")],
        [InlineKeyboardButton("📊 Быстрая статистика", callback_data="assistant_stats")],
        [InlineKeyboardButton("💡 Примеры вопросов", callback_data="assistant_examples")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_to_main")],
    ]
    return InlineKeyboardMarkup(keyboard)
