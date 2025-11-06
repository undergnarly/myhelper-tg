"""
MyHelper Telegram Bot
Main bot file with handlers for finances, ideas, and contacts
"""
import os
import logging
from datetime import datetime
from dotenv import load_dotenv

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

from database import Database
from utils.ai_parser import AIParser
from utils.ai_assistant import AIAssistant
from utils.keyboards import (
    get_main_menu_keyboard,
    get_finances_keyboard,
    get_personal_finance_keyboard,
    get_eoa_finance_keyboard,
    get_ideas_keyboard,
    get_ideas_action_keyboard,
    get_contacts_keyboard,
    get_contacts_action_keyboard,
    get_cancel_keyboard,
    get_back_button,
    get_assistant_keyboard,
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize database and AI parser
db = Database()
ai_parser = AIParser(api_key=os.getenv('GROQ_API_KEY'))
ai_assistant = AIAssistant(db=db, api_key=os.getenv('GROQ_API_KEY'))

# Conversation states
(FINANCE_PERSONAL_INPUT, FINANCE_EOA_INPUT,
 IDEA_INPUT, CONTACT_INPUT, ASSISTANT_QUESTION) = range(5)


# Helper function to save user data
def ensure_user(update: Update):
    """Ensure user is in database"""
    user = update.effective_user
    db.add_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )


# Start command
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    ensure_user(update)
    await update.message.reply_text(
        "👋 Привет! Я MyHelper - ваш личный помощник.\n\n"
        "Я помогу вам:\n"
        "💰 Отслеживать финансы\n"
        "💡 Сохранять идеи\n"
        "👥 Управлять контактами\n\n"
        "Выберите категорию:",
        reply_markup=get_main_menu_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_text = """
📖 <b>Помощь по использованию бота</b>

<b>💰 Финансы:</b>
• Личные траты: просто опишите трату
  Пример: "Покушал в Бургер кинг на 150000 idr"
• EOA траты: укажите номер инвойса и сумму
  Пример: "Invoice #12345, 500 USD"

<b>💡 Идеи:</b>
• Сохраняйте идеи как текст
• Категории: Личные и Рабочие

<b>👥 Контакты:</b>
• Сохраняйте важные контакты
• Формат: Имя, телефон, описание

<b>🤖 AI Ассистент:</b>
• Задавайте вопросы о ваших данных
• Анализируйте финансы
• Ищите информацию в идеях и контактах
• Получайте статистику и расчеты

<b>Команды:</b>
/start - Главное меню
/help - Эта справка
/stats - Статистика финансов
"""
    await update.message.reply_text(help_text, parse_mode='HTML')


# Main menu handlers
async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show main menu"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🏠 Главное меню\n\nВыберите категорию:",
        reply_markup=get_main_menu_keyboard()
    )


# ============ FINANCES HANDLERS ============

async def finances_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show finances menu"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "💰 Финансы\n\nВыберите категорию:",
        reply_markup=get_finances_keyboard()
    )


async def personal_finance_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show personal finance categories"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "💳 Личные финансы\n\nВыберите категорию:",
        reply_markup=get_personal_finance_keyboard()
    )


async def finance_personal_subcategory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle personal finance subcategory selection"""
    query = update.callback_query
    await query.answer()

    # Extract subcategory from callback data
    subcategory_map = {
        'finance_personal_food': 'Еда',
        'finance_personal_travel': 'Путешествия',
        'finance_personal_housing': 'Проживание',
        'finance_personal_shopping': 'Шоппинг',
        'finance_personal_medical': 'Медицина',
        'finance_personal_other': 'Другое',
    }

    subcategory = subcategory_map.get(query.data, 'Другое')
    context.user_data['finance_category'] = 'Личные'
    context.user_data['finance_subcategory'] = subcategory

    await query.edit_message_text(
        f"💳 {subcategory}\n\n"
        "Опишите вашу трату в свободной форме.\n"
        "Например: 'Покушал в Бургер кинг на 150000 idr'\n\n"
        "Напишите сообщение:",
        reply_markup=get_cancel_keyboard()
    )

    return FINANCE_PERSONAL_INPUT


async def finance_personal_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process personal finance input"""
    user_text = update.message.text
    user_id = update.effective_user.id

    category = context.user_data.get('finance_category', 'Личные')
    subcategory = context.user_data.get('finance_subcategory', 'Другое')

    # Parse the text
    parsed = ai_parser.parse_finance_text(user_text, category, subcategory)

    # Save to database
    record_id = db.add_finance(
        user_id=user_id,
        category=category,
        subcategory=subcategory,
        description=parsed['description'],
        amount=parsed['amount'],
        currency=parsed['currency']
    )

    await update.message.reply_text(
        f"✅ Трата сохранена!\n\n"
        f"📝 Описание: {parsed['description']}\n"
        f"💵 Сумма: {parsed['amount']} {parsed['currency']}\n"
        f"📁 Категория: {category} → {subcategory}",
        reply_markup=get_main_menu_keyboard()
    )

    return ConversationHandler.END


async def eoa_finance_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show EOA finance menu"""
    query = update.callback_query
    await query.answer()

    # Extract country from callback data
    country_map = {
        'finance_eoa_malaysia': 'Malaysia',
        'finance_eoa_indonesia': 'Indonesia',
        'finance_eoa_thailand': 'Thailand',
    }

    country = country_map.get(query.data, 'Malaysia')
    context.user_data['eoa_country'] = country

    flag_map = {
        'Malaysia': '🇲🇾',
        'Indonesia': '🇮🇩',
        'Thailand': '🇹🇭',
    }

    await query.edit_message_text(
        f"{flag_map[country]} EOA {country}\n\nВыберите действие:",
        reply_markup=get_eoa_finance_keyboard(country.lower())
    )


async def add_eoa_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start adding EOA expense"""
    query = update.callback_query
    await query.answer()

    country = context.user_data.get('eoa_country', 'Malaysia')
    context.user_data['finance_category'] = f'EOA {country}'

    await query.edit_message_text(
        f"💼 EOA {country}\n\n"
        "Введите номер инвойса и сумму.\n"
        "Например: 'Invoice #12345, 500 USD'\n\n"
        "Напишите сообщение:",
        reply_markup=get_cancel_keyboard()
    )

    return FINANCE_EOA_INPUT


async def finance_eoa_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process EOA finance input"""
    user_text = update.message.text
    user_id = update.effective_user.id

    category = context.user_data.get('finance_category', 'EOA Malaysia')

    # Parse the text
    parsed = ai_parser.parse_finance_text(user_text, category)

    # Save to database
    record_id = db.add_finance(
        user_id=user_id,
        category=category,
        description=parsed['description'],
        amount=parsed['amount'],
        currency=parsed['currency'],
        invoice_number=parsed['invoice_number']
    )

    await update.message.reply_text(
        f"✅ EOA трата сохранена!\n\n"
        f"🧾 Invoice: {parsed['invoice_number'] or 'N/A'}\n"
        f"💵 Сумма: {parsed['amount']} {parsed['currency']}\n"
        f"📁 Категория: {category}",
        reply_markup=get_main_menu_keyboard()
    )

    return ConversationHandler.END


async def view_eoa_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View EOA expenses"""
    query = update.callback_query
    await query.answer()

    # Extract country from callback
    country = query.data.replace('view_eoa_', '').capitalize()
    user_id = update.effective_user.id
    category = f'EOA {country}'

    records = db.get_finances(user_id, category, limit=10)

    if not records:
        await query.edit_message_text(
            f"📭 Нет записей для {category}",
            reply_markup=get_eoa_finance_keyboard(country.lower())
        )
        return

    text = f"📊 {category} - последние 10 записей:\n\n"
    for record in records:
        date = datetime.fromisoformat(record['created_at']).strftime('%d.%m.%Y')
        text += f"📅 {date}\n"
        text += f"🧾 Invoice: {record['invoice_number'] or 'N/A'}\n"
        text += f"💵 {record['amount']} {record['currency']}\n"
        if record['description']:
            text += f"📝 {record['description']}\n"
        text += "\n"

    await query.edit_message_text(
        text,
        reply_markup=get_eoa_finance_keyboard(country.lower())
    )


async def finance_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show finance statistics"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    summary = db.get_finance_summary(user_id)

    if not summary:
        await query.edit_message_text(
            "📭 Нет финансовых данных",
            reply_markup=get_back_button("back_to_finances")
        )
        return

    text = "📊 Общая статистика финансов:\n\n"
    for item in summary:
        text += f"💰 {item['currency']}:\n"
        text += f"  • Всего записей: {item['count']}\n"
        text += f"  • Сумма: {item['total']:.2f}\n"
        text += f"  • Средняя: {item['average']:.2f}\n\n"

    await query.edit_message_text(
        text,
        reply_markup=get_back_button("back_to_finances")
    )


# ============ IDEAS HANDLERS ============

async def ideas_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show ideas menu"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "💡 Идеи\n\nВыберите категорию:",
        reply_markup=get_ideas_keyboard()
    )


async def ideas_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle ideas category selection"""
    query = update.callback_query
    await query.answer()

    category_map = {
        'ideas_personal': 'Личные',
        'ideas_work': 'Рабочие',
    }

    category = category_map.get(query.data, 'Личные')
    context.user_data['ideas_category'] = category

    await query.edit_message_text(
        f"💡 {category} идеи\n\nВыберите действие:",
        reply_markup=get_ideas_action_keyboard(category.lower())
    )


async def add_idea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start adding idea"""
    query = update.callback_query
    await query.answer()

    category = context.user_data.get('ideas_category', 'Личные')

    await query.edit_message_text(
        f"💡 Новая идея ({category})\n\n"
        "Напишите вашу идею:",
        reply_markup=get_cancel_keyboard()
    )

    return IDEA_INPUT


async def idea_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process idea input"""
    user_text = update.message.text
    user_id = update.effective_user.id
    category = context.user_data.get('ideas_category', 'Личные')

    # Save to database
    idea_id = db.add_idea(user_id, category, user_text)

    await update.message.reply_text(
        f"✅ Идея сохранена!\n\n"
        f"📝 {user_text[:100]}{'...' if len(user_text) > 100 else ''}\n"
        f"📁 Категория: {category}",
        reply_markup=get_main_menu_keyboard()
    )

    return ConversationHandler.END


async def view_ideas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View ideas"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id

    # Check if viewing all or specific category
    if query.data == 'ideas_view_all':
        category = None
        title = "Все идеи"
    else:
        category_name = query.data.replace('view_ideas_', '')
        category = 'Личные' if category_name == 'личные' else 'Рабочие'
        title = f"{category} идеи"

    ideas = db.get_ideas(user_id, category, limit=20)

    if not ideas:
        await query.edit_message_text(
            f"📭 Нет сохраненных идей",
            reply_markup=get_back_button("back_to_ideas")
        )
        return

    text = f"💡 {title}:\n\n"
    for i, idea in enumerate(ideas, 1):
        date = datetime.fromisoformat(idea['created_at']).strftime('%d.%m.%Y')
        text += f"{i}. [{idea['category']}] {date}\n"
        text += f"{idea['content'][:150]}{'...' if len(idea['content']) > 150 else ''}\n\n"

    await query.edit_message_text(
        text,
        reply_markup=get_back_button("back_to_ideas")
    )


# ============ CONTACTS HANDLERS ============

async def contacts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show contacts menu"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "👥 Контакты\n\nВыберите категорию:",
        reply_markup=get_contacts_keyboard()
    )


async def contacts_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle contacts category selection"""
    query = update.callback_query
    await query.answer()

    category_map = {
        'contacts_personal': 'Личные',
        'contacts_work': 'Рабочие',
    }

    category = category_map.get(query.data, 'Личные')
    context.user_data['contacts_category'] = category

    await query.edit_message_text(
        f"👥 {category} контакты\n\nВыберите действие:",
        reply_markup=get_contacts_action_keyboard(category.lower())
    )


async def add_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start adding contact"""
    query = update.callback_query
    await query.answer()

    category = context.user_data.get('contacts_category', 'Личные')

    await query.edit_message_text(
        f"👤 Новый контакт ({category})\n\n"
        "Введите информацию о контакте в формате:\n"
        "Имя, телефон, описание\n\n"
        "Например: 'Иван Петров, +62123456789, Коллега из Индонезии'",
        reply_markup=get_cancel_keyboard()
    )

    return CONTACT_INPUT


async def contact_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process contact input"""
    user_text = update.message.text
    user_id = update.effective_user.id
    category = context.user_data.get('contacts_category', 'Личные')

    # Simple parsing: split by comma
    parts = [p.strip() for p in user_text.split(',')]

    name = parts[0] if len(parts) > 0 else user_text
    phone = parts[1] if len(parts) > 1 else None
    description = parts[2] if len(parts) > 2 else None

    # Save to database
    contact_id = db.add_contact(user_id, category, name, phone, description)

    await update.message.reply_text(
        f"✅ Контакт сохранен!\n\n"
        f"👤 Имя: {name}\n"
        f"📞 Телефон: {phone or 'N/A'}\n"
        f"📝 Описание: {description or 'N/A'}\n"
        f"📁 Категория: {category}",
        reply_markup=get_main_menu_keyboard()
    )

    return ConversationHandler.END


async def view_contacts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View contacts"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id

    # Check if viewing all or specific category
    if query.data == 'contacts_view_all':
        category = None
        title = "Все контакты"
    else:
        category_name = query.data.replace('view_contacts_', '')
        category = 'Личные' if category_name == 'личные' else 'Рабочие'
        title = f"{category} контакты"

    contacts = db.get_contacts(user_id, category, limit=50)

    if not contacts:
        await query.edit_message_text(
            f"📭 Нет сохраненных контактов",
            reply_markup=get_back_button("back_to_contacts")
        )
        return

    text = f"👥 {title}:\n\n"
    for contact in contacts:
        text += f"👤 {contact['name']}\n"
        if contact['phone']:
            text += f"📞 {contact['phone']}\n"
        if contact['description']:
            text += f"📝 {contact['description']}\n"
        text += f"📁 {contact['category']}\n\n"

    await query.edit_message_text(
        text,
        reply_markup=get_back_button("back_to_contacts")
    )


# ============ COMMON HANDLERS ============

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel current operation"""
    query = update.callback_query
    if query:
        await query.answer()
        await query.edit_message_text(
            "❌ Операция отменена",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            "❌ Операция отменена",
            reply_markup=get_main_menu_keyboard()
        )
    return ConversationHandler.END


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command"""
    user_id = update.effective_user.id
    summary = db.get_finance_summary(user_id)

    if not summary:
        await update.message.reply_text("📭 Нет финансовых данных")
        return

    text = "📊 Общая статистика финансов:\n\n"
    for item in summary:
        text += f"💰 {item['currency']}:\n"
        text += f"  • Всего записей: {item['count']}\n"
        text += f"  • Сумма: {item['total']:.2f}\n"
        text += f"  • Средняя: {item['average']:.2f}\n\n"

    await update.message.reply_text(text, reply_markup=get_main_menu_keyboard())


# ============ AI ASSISTANT HANDLERS ============

async def assistant_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show AI assistant menu"""
    query = update.callback_query
    await query.answer()

    groq_status = "✅ Groq AI (llama-3.1-70b)" if ai_assistant.use_groq else "⚠️ Базовый режим (без AI)"

    await query.edit_message_text(
        f"🤖 <b>AI Ассистент</b>\n\n"
        f"Статус: {groq_status}\n\n"
        f"Я могу помочь вам:\n"
        f"• Анализировать финансы\n"
        f"• Искать информацию в идеях\n"
        f"• Находить контакты\n"
        f"• Делать расчеты и статистику\n\n"
        f"Выберите действие:",
        reply_markup=get_assistant_keyboard(),
        parse_mode='HTML'
    )


async def assistant_ask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start asking assistant"""
    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        "🤖 <b>AI Ассистент</b>\n\n"
        "Задайте мне вопрос о ваших данных.\n\n"
        "<b>Примеры вопросов:</b>\n"
        "• Сколько я потратил на еду?\n"
        "• Покажи мои траты по категориям\n"
        "• Какие у меня были рабочие идеи?\n"
        "• Найди контакт Ивана\n"
        "• Сколько всего потратил в IDR?\n\n"
        "Напишите ваш вопрос:",
        reply_markup=get_cancel_keyboard(),
        parse_mode='HTML'
    )

    return ASSISTANT_QUESTION


async def assistant_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process assistant question"""
    user_text = update.message.text
    user_id = update.effective_user.id

    # Send typing action
    await update.message.chat.send_action("typing")

    # Get answer from AI assistant
    answer = ai_assistant.ask(user_id, user_text)

    await update.message.reply_text(
        answer,
        reply_markup=get_assistant_keyboard(),
        parse_mode='HTML'
    )

    return ConversationHandler.END


async def assistant_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show quick statistics"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id

    # Get quick summary
    answer = ai_assistant._format_summary_answer(
        ai_assistant.get_user_context(user_id)
    )

    await query.edit_message_text(
        answer,
        reply_markup=get_assistant_keyboard(),
        parse_mode='HTML'
    )


async def assistant_examples(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show example questions"""
    query = update.callback_query
    await query.answer()

    examples_text = """
🤖 <b>Примеры вопросов AI Ассистенту</b>

<b>💰 Финансы:</b>
• Сколько я потратил на еду в этом месяце?
• Покажи мои траты по категориям
• Какая средняя трата на путешествия?
• Сколько всего потратил в IDR?
• Какие были последние траты EOA?
• На что я трачу больше всего?

<b>💡 Идеи:</b>
• Покажи мои рабочие идеи
• Какие у меня были личные идеи?
• Найди идеи про проект
• Сколько всего идей?

<b>👥 Контакты:</b>
• Найди контакт Ивана
• Покажи все рабочие контакты
• Есть ли у меня контакт из Индонезии?
• Сколько у меня контактов?

<b>📊 Общее:</b>
• Покажи общую статистику
• Что у меня есть в базе?
• Дай сводку по всем данным
"""

    await query.edit_message_text(
        examples_text,
        reply_markup=get_assistant_keyboard(),
        parse_mode='HTML'
    )


# Main function
def main():
    """Start the bot"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not found in .env file!")
        return

    # Create application
    application = Application.builder().token(token).build()

    # Command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))

    # Conversation handler for personal finances
    finance_personal_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(finance_personal_subcategory, pattern='^finance_personal_')
        ],
        states={
            FINANCE_PERSONAL_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, finance_personal_input)
            ],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern='^cancel$')],
    )

    # Conversation handler for EOA finances
    finance_eoa_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(add_eoa_expense, pattern='^add_eoa_')
        ],
        states={
            FINANCE_EOA_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, finance_eoa_input)
            ],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern='^cancel$')],
    )

    # Conversation handler for ideas
    ideas_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(add_idea, pattern='^add_idea_')
        ],
        states={
            IDEA_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, idea_input)
            ],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern='^cancel$')],
    )

    # Conversation handler for contacts
    contacts_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(add_contact, pattern='^add_contact_')
        ],
        states={
            CONTACT_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, contact_input)
            ],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern='^cancel$')],
    )

    # Conversation handler for AI assistant
    assistant_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(assistant_ask, pattern='^assistant_ask$')
        ],
        states={
            ASSISTANT_QUESTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, assistant_question)
            ],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern='^cancel$')],
    )

    # Add conversation handlers
    application.add_handler(finance_personal_conv)
    application.add_handler(finance_eoa_conv)
    application.add_handler(ideas_conv)
    application.add_handler(contacts_conv)
    application.add_handler(assistant_conv)

    # Callback query handlers (menu navigation)
    application.add_handler(CallbackQueryHandler(show_main_menu, pattern='^back_to_main$'))
    application.add_handler(CallbackQueryHandler(finances_menu, pattern='^menu_finances$'))
    application.add_handler(CallbackQueryHandler(finances_menu, pattern='^back_to_finances$'))
    application.add_handler(CallbackQueryHandler(personal_finance_menu, pattern='^finance_personal$'))
    application.add_handler(CallbackQueryHandler(eoa_finance_menu, pattern='^finance_eoa_'))
    application.add_handler(CallbackQueryHandler(view_eoa_expenses, pattern='^view_eoa_'))
    application.add_handler(CallbackQueryHandler(finance_stats, pattern='^finance_stats$'))

    application.add_handler(CallbackQueryHandler(ideas_menu, pattern='^menu_ideas$'))
    application.add_handler(CallbackQueryHandler(ideas_menu, pattern='^back_to_ideas$'))
    application.add_handler(CallbackQueryHandler(ideas_category, pattern='^ideas_(personal|work)$'))
    application.add_handler(CallbackQueryHandler(view_ideas, pattern='^(ideas_view_all|view_ideas_)'))

    application.add_handler(CallbackQueryHandler(contacts_menu, pattern='^menu_contacts$'))
    application.add_handler(CallbackQueryHandler(contacts_menu, pattern='^back_to_contacts$'))
    application.add_handler(CallbackQueryHandler(contacts_category, pattern='^contacts_(personal|work)$'))
    application.add_handler(CallbackQueryHandler(view_contacts, pattern='^(contacts_view_all|view_contacts_)'))

    application.add_handler(CallbackQueryHandler(assistant_menu, pattern='^menu_assistant$'))
    application.add_handler(CallbackQueryHandler(assistant_stats, pattern='^assistant_stats$'))
    application.add_handler(CallbackQueryHandler(assistant_examples, pattern='^assistant_examples$'))

    # Start bot
    logger.info("Bot started!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
