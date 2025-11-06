"""
AI Assistant module for intelligent chat with database access
Provides personal assistant functionality
"""
import json
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from database import Database


class AIAssistant:
    def __init__(self, db: Database, api_key: Optional[str] = None):
        """Initialize AI assistant"""
        self.db = db
        self.api_key = api_key
        self.use_groq = api_key is not None

        if self.use_groq:
            try:
                from groq import Groq
                self.client = Groq(api_key=api_key)
            except ImportError:
                print("Groq not available")
                self.use_groq = False

    def get_user_context(self, user_id: int) -> Dict:
        """Get comprehensive user data for context"""
        context = {
            'finances': self._get_finance_context(user_id),
            'ideas': self._get_ideas_context(user_id),
            'contacts': self._get_contacts_context(user_id),
        }
        return context

    def _get_finance_context(self, user_id: int) -> Dict:
        """Get financial data context"""
        # Get all finances
        all_finances = self.db.get_finances(user_id, limit=100)

        # Get summary
        summary = self.db.get_finance_summary(user_id)

        # Get recent transactions (last 30 days)
        recent_finances = [f for f in all_finances if self._is_recent(f['created_at'], days=30)]

        # Group by category
        by_category = {}
        for finance in all_finances:
            cat = finance['category']
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(finance)

        # Calculate totals by category
        category_totals = {}
        for cat, items in by_category.items():
            category_totals[cat] = {}
            for item in items:
                currency = item['currency'] or 'UNKNOWN'
                if currency not in category_totals[cat]:
                    category_totals[cat][currency] = 0
                category_totals[cat][currency] += item['amount']

        return {
            'total_records': len(all_finances),
            'recent_records': len(recent_finances),
            'summary': summary,
            'category_totals': category_totals,
            'by_category': {cat: len(items) for cat, items in by_category.items()},
            'recent_transactions': recent_finances[:10],  # Last 10 recent
            'all_transactions': all_finances[:50],  # Last 50 for context
        }

    def _get_ideas_context(self, user_id: int) -> Dict:
        """Get ideas context"""
        all_ideas = self.db.get_ideas(user_id, limit=100)

        personal = [i for i in all_ideas if i['category'] == 'Личные']
        work = [i for i in all_ideas if i['category'] == 'Рабочие']

        return {
            'total': len(all_ideas),
            'personal': len(personal),
            'work': len(work),
            'recent_ideas': all_ideas[:10],
            'all_ideas': all_ideas,
        }

    def _get_contacts_context(self, user_id: int) -> Dict:
        """Get contacts context"""
        all_contacts = self.db.get_contacts(user_id, limit=100)

        personal = [c for c in all_contacts if c['category'] == 'Личные']
        work = [c for c in all_contacts if c['category'] == 'Рабочие']

        return {
            'total': len(all_contacts),
            'personal': len(personal),
            'work': len(work),
            'all_contacts': all_contacts,
        }

    def _is_recent(self, date_str: str, days: int = 30) -> bool:
        """Check if date is within last N days"""
        try:
            date = datetime.fromisoformat(date_str)
            return (datetime.now() - date).days <= days
        except:
            return False

    def ask(self, user_id: int, question: str) -> str:
        """
        Ask AI assistant a question
        Returns intelligent answer based on user data
        """
        if not self.use_groq:
            return self._fallback_answer(user_id, question)

        # Get user context
        context = self.get_user_context(user_id)

        # Build system prompt
        system_prompt = self._build_system_prompt(context)

        try:
            response = self.client.chat.completions.create(
                model="llama-3.1-70b-versatile",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question}
                ],
                temperature=0.7,
                max_tokens=1000
            )

            return response.choices[0].message.content
        except Exception as e:
            print(f"AI Assistant error: {e}")
            return self._fallback_answer(user_id, question)

    def _build_system_prompt(self, context: Dict) -> str:
        """Build system prompt with user data context"""

        # Format finance summary
        finance_summary = "📊 Финансовая статистика:\n"
        if context['finances']['summary']:
            for item in context['finances']['summary']:
                finance_summary += f"- {item['currency']}: {item['count']} записей, Всего: {item['total']:.2f}, Средняя: {item['average']:.2f}\n"
        else:
            finance_summary += "Нет данных о финансах\n"

        # Format category totals
        category_info = "\n📁 По категориям:\n"
        for cat, totals in context['finances']['category_totals'].items():
            category_info += f"- {cat}:\n"
            for currency, amount in totals.items():
                category_info += f"  {currency}: {amount:.2f}\n"

        # Format recent transactions
        recent_txn = "\n💳 Последние транзакции:\n"
        for txn in context['finances']['recent_transactions'][:5]:
            date = datetime.fromisoformat(txn['created_at']).strftime('%d.%m.%Y')
            recent_txn += f"- {date}: {txn['description']} - {txn['amount']} {txn['currency']} ({txn['category']})\n"

        # Format ideas
        ideas_info = f"\n💡 Идеи: Всего {context['ideas']['total']} (Личные: {context['ideas']['personal']}, Рабочие: {context['ideas']['work']})\n"
        if context['ideas']['recent_ideas']:
            ideas_info += "Последние идеи:\n"
            for idea in context['ideas']['recent_ideas'][:3]:
                ideas_info += f"- [{idea['category']}] {idea['content'][:100]}...\n"

        # Format contacts
        contacts_info = f"\n👥 Контакты: Всего {context['contacts']['total']} (Личные: {context['contacts']['personal']}, Рабочие: {context['contacts']['work']})\n"

        system_prompt = f"""Ты - личный AI ассистент MyHelper. У тебя есть доступ к данным пользователя из базы данных.

ВАЖНО: Ты должен отвечать на русском языке, быть полезным и точным. Используй данные из контекста для ответов.

ДАННЫЕ ПОЛЬЗОВАТЕЛЯ:
{finance_summary}
{category_info}
{recent_txn}
{ideas_info}
{contacts_info}

ВОЗМОЖНОСТИ:
1. Анализировать финансы (траты, статистика, тренды)
2. Находить информацию в идеях
3. Искать контакты
4. Делать расчеты и сравнения
5. Давать рекомендации на основе данных

ИНСТРУКЦИИ:
- Используй данные из контекста для точных ответов
- Делай расчеты когда нужно
- Будь конкретным и полезным
- Если данных недостаточно, скажи об этом
- Форматируй ответы красиво с эмодзи

ПРИМЕРЫ ВОПРОСОВ:
- "Сколько я потратил на еду в этом месяце?"
- "Покажи мои траты по категориям"
- "Найди контакт Ивана"
- "Какие у меня были рабочие идеи?"
- "На что я трачу больше всего?"
- "Сколько всего потратил в IDR?"

Отвечай четко и по делу, используя данные выше.
"""
        return system_prompt

    def _fallback_answer(self, user_id: int, question: str) -> str:
        """Fallback answer without OpenAI (basic analytics)"""
        question_lower = question.lower()
        context = self.get_user_context(user_id)

        # Check what user is asking about
        if any(word in question_lower for word in ['трат', 'финанс', 'денег', 'потрат', 'стоимость']):
            return self._format_finance_answer(context)

        elif any(word in question_lower for word in ['идея', 'идеи']):
            return self._format_ideas_answer(context)

        elif any(word in question_lower for word in ['контакт', 'номер', 'телефон']):
            return self._format_contacts_answer(context, question)

        elif any(word in question_lower for word in ['статистик', 'итог', 'всего', 'общ']):
            return self._format_summary_answer(context)

        else:
            return (
                "🤖 Для полноценной работы AI ассистента нужен OpenAI API ключ.\n\n"
                "Базовый режим поддерживает:\n"
                "• Вопросы о финансах/тратах\n"
                "• Вопросы об идеях\n"
                "• Поиск контактов\n"
                "• Общую статистику\n\n"
                "Попробуйте переформулировать вопрос или добавьте OPENAI_API_KEY в .env файл."
            )

    def _format_finance_answer(self, context: Dict) -> str:
        """Format finance answer"""
        finances = context['finances']

        answer = "💰 <b>Ваши финансы:</b>\n\n"

        if finances['summary']:
            answer += "📊 Общая статистика:\n"
            for item in finances['summary']:
                answer += f"• {item['currency']}: {item['count']} транзакций, всего {item['total']:.2f}\n"
            answer += "\n"

        if finances['category_totals']:
            answer += "📁 По категориям:\n"
            for cat, totals in finances['category_totals'].items():
                answer += f"<b>{cat}</b>:\n"
                for currency, amount in totals.items():
                    answer += f"  • {currency}: {amount:.2f}\n"
            answer += "\n"

        if finances['recent_transactions']:
            answer += "💳 Последние 5 транзакций:\n"
            for txn in finances['recent_transactions'][:5]:
                date = datetime.fromisoformat(txn['created_at']).strftime('%d.%m.%Y')
                answer += f"• {date}: {txn['description'][:30]} - {txn['amount']} {txn['currency']}\n"

        if not finances['summary']:
            answer = "📭 У вас пока нет финансовых записей."

        return answer

    def _format_ideas_answer(self, context: Dict) -> str:
        """Format ideas answer"""
        ideas = context['ideas']

        answer = f"💡 <b>Ваши идеи:</b>\n\n"
        answer += f"Всего: {ideas['total']} идей\n"
        answer += f"• Личные: {ideas['personal']}\n"
        answer += f"• Рабочие: {ideas['work']}\n\n"

        if ideas['recent_ideas']:
            answer += "Последние идеи:\n"
            for i, idea in enumerate(ideas['recent_ideas'][:5], 1):
                date = datetime.fromisoformat(idea['created_at']).strftime('%d.%m.%Y')
                answer += f"{i}. [{idea['category']}] {date}\n"
                answer += f"   {idea['content'][:100]}{'...' if len(idea['content']) > 100 else ''}\n\n"
        else:
            answer = "📭 У вас пока нет сохраненных идей."

        return answer

    def _format_contacts_answer(self, context: Dict, question: str) -> str:
        """Format contacts answer"""
        contacts = context['contacts']

        # Try to find specific contact by name in question
        words = question.split()
        search_results = []
        for word in words:
            if len(word) > 2:  # Skip short words
                for contact in contacts['all_contacts']:
                    if word.lower() in contact['name'].lower():
                        if contact not in search_results:
                            search_results.append(contact)

        if search_results:
            answer = "👥 <b>Найденные контакты:</b>\n\n"
            for contact in search_results[:5]:
                answer += f"👤 <b>{contact['name']}</b>\n"
                if contact['phone']:
                    answer += f"📞 {contact['phone']}\n"
                if contact['description']:
                    answer += f"📝 {contact['description']}\n"
                answer += f"📁 {contact['category']}\n\n"
        else:
            answer = f"👥 <b>Ваши контакты:</b>\n\n"
            answer += f"Всего: {contacts['total']} контактов\n"
            answer += f"• Личные: {contacts['personal']}\n"
            answer += f"• Рабочие: {contacts['work']}\n\n"

            if contacts['all_contacts']:
                answer += "Все контакты:\n"
                for contact in contacts['all_contacts'][:10]:
                    answer += f"• {contact['name']}"
                    if contact['phone']:
                        answer += f" - {contact['phone']}"
                    answer += "\n"
            else:
                answer = "📭 У вас пока нет сохраненных контактов."

        return answer

    def _format_summary_answer(self, context: Dict) -> str:
        """Format overall summary"""
        answer = "📊 <b>Общая статистика:</b>\n\n"

        # Finances
        answer += "💰 <b>Финансы:</b>\n"
        if context['finances']['summary']:
            for item in context['finances']['summary']:
                answer += f"• {item['currency']}: {item['total']:.2f} ({item['count']} транзакций)\n"
        else:
            answer += "Нет данных\n"

        answer += f"\n💡 <b>Идеи:</b> {context['ideas']['total']} шт.\n"
        answer += f"👥 <b>Контакты:</b> {context['contacts']['total']} шт.\n"

        return answer
