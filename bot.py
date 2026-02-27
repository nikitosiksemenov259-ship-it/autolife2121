import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import datetime
import re
from collections import defaultdict

# Токен твоего бота (рабочий)
API_TOKEN = '8671442181:AAF7-dPBVOUS4UoLuIaw2Yb30kNDpuNrOiY'

# ID группы (замени на свой после получения)
GROUP_ID = -1003581735729  # Пример, нужно заменить на реальный

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ---------- ХРАНИЛИЩЕ ДАННЫХ (временное) ----------
user_data = {
    'warnings': defaultdict(int),  # Счётчик предупреждений
    'suggestions': defaultdict(list),  # Идеи пользователей
    'muted': {},  # Заглушенные пользователи
    'rating': defaultdict(int)  # Рейтинг активности
}

# Запрещённые слова и ссылки
BANNED_PATTERNS = [
    r'https?://\S+',  # ссылки
    r't\.me/\S+',  # telegram ссылки
    r'@\w+',  # упоминания (кроме админов)
    r'(спам|реклама|продам|куплю|цена|руб)'
]

# Список разрешённых админов (добавь свои ID)
ADMIN_IDS = [7626786745]  # Замени на свой Telegram ID


# ---------- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ----------

def check_for_spam(text: str) -> bool:
    """Проверка текста на спам"""
    if not text:
        return False
    text_lower = text.lower()
    for pattern in BANNED_PATTERNS:
        if re.search(pattern, text_lower):
            return True
    return False


async def is_admin(user_id: int) -> bool:
    """Проверка, является ли пользователь админом"""
    return user_id in ADMIN_IDS


# ---------- КОМАНДЫ ----------

# /start - приветствие с красивыми кнопками
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Создаём клавиатуру
    keyboard = [
        [InlineKeyboardButton("📏 Правила", callback_data='rules'),
         InlineKeyboardButton("🆘 Помощь", callback_data='help')],
        [InlineKeyboardButton("💡 Предложить идею", callback_data='suggest'),
         InlineKeyboardButton("📊 Моя статистика", callback_data='mystats')],
        [InlineKeyboardButton("📢 Канал AUTO LIFE", url='https://t.me/autolife21'),
         InlineKeyboardButton("👥 Группа идей", url='https://t.me/+hdR7kjcJGJU0ZjYy')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Приветствие с красивым оформлением
    welcome_text = (
        f"🚗 **ДОБРО ПОЖАЛОВАТЬ, {update.effective_user.first_name}!** 🚗\n\n"
        "Я — 🤖 **Хранитель порядка** группы **Банк идей** канала AUTO LIFE.\n\n"
        "🔹 **Мои возможности:**\n"
        "├ Слежу за порядком и удаляю спам\n"
        "├ Приветствую новых участников\n"
        "├ Принимаю и сохраняю идеи\n"
        "├ Веду статистику активности\n"
        "└ Помогаю с навигацией\n\n"
        "👇 **Выбери действие:**"
    )

    await update.message.reply_text(
        welcome_text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

    # Добавляем рейтинг за активность
    user_data['rating'][update.effective_user.id] += 1


# /rules - подробные правила
async def rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rules_text = (
        "📏 **ПРАВИЛА ГРУППЫ «БАНК ИДЕЙ»**\n\n"
        "**1️⃣ НЕ СПАМИТЬ** ❌\n"
        "   • Запрещены любые ссылки\n"
        "   • Запрещена реклама\n"
        "   • Только обсуждение идей\n\n"
        "**2️⃣ УВАЖАТЬ ДРУГ ДРУГА** 🤝\n"
        "   • Никаких оскорблений\n"
        "   • Никакого хамства\n"
        "   • Конструктивная критика приветствуется\n\n"
        "**3️⃣ ТОЛЬКО АВТОТЕМАТИКА** 🚗\n"
        "   • Предлагаем идеи про машины\n"
        "   • Марки, модели, сравнения\n"
        "   • Тест-драйвы, обзоры, новости\n\n"
        "**4️⃣ ФОРМАТ ИДЕИ** 💡\n"
        "   • Марка и модель\n"
        "   • О чём сделать пост\n"
        "   • Можно добавить ссылку-пример\n\n"
        "**⚠️ СИСТЕМА НАКАЗАНИЙ:**\n"
        "├ 1 предупреждение — устно\n"
        "├ 2 предупреждения — мут на день\n"
        "└ 3 предупреждения — бан\n\n"
        "🔴 **Нарушения фиксируются автоматически!**"
    )

    await update.message.reply_text(rules_text, parse_mode='Markdown')


# /help - расширенная помощь
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "🆘 **ПОМОЩЬ ПО БОТУ**\n\n"
        "**📌 ОСНОВНЫЕ КОМАНДЫ:**\n"
        "• /start — главное меню\n"
        "• /rules — правила группы\n"
        "• /help — эта справка\n\n"
        "**💡 РАБОТА С ИДЕЯМИ:**\n"
        "• /suggest — предложить идею\n"
        "• /mysuggestions — мои идеи\n"
        "• /topideas — топ идей (скоро)\n\n"
        "**📊 СТАТИСТИКА:**\n"
        "• /mystats — моя статистика\n"
        "• /globalstats — общая статистика\n"
        "• /rating — рейтинг участников\n\n"
        "**👮 БЕЗОПАСНОСТЬ:**\n"
        "• /report — пожаловаться\n"
        "• /admins — контакты админов\n"
        "• /rules — напомнить правила\n\n"
        "📢 **Админ:** @weekzq"
    )

    await update.message.reply_text(help_text, parse_mode='Markdown')


# /suggest - предложить идею
async def suggest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    suggest_text = (
        "💡 **ПРЕДЛОЖИТЬ ИДЕЮ ДЛЯ КАНАЛА**\n\n"
        "Напиши свою идею в **следующем сообщении**.\n\n"
        "**Формат:**\n"
        "```\nМарка и модель: BMW X5\n"
        "Тема: Сравнение с Mercedes GLE\n"
        "Детали: Плюсы и минусы, стоимость владения, надёжность\n```\n\n"
        "**Или просто опиши своими словами!**\n\n"
        "✅ Лучшие идеи попадут в канал с упоминанием автора!"
    )

    await update.message.reply_text(suggest_text, parse_mode='Markdown')

    # Устанавливаем флаг, что ждём идею от пользователя
    context.user_data['awaiting_suggestion'] = True


# /mysuggestions - мои идеи
async def my_suggestions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    suggestions = user_data['suggestions'].get(user_id, [])

    if not suggestions:
        await update.message.reply_text(
            "📭 **У тебя пока нет идей.**\n\n"
            "Хочешь предложить? Напиши /suggest"
        )
        return

    text = "📋 **МОИ ПРЕДЛОЖЕННЫЕ ИДЕИ:**\n\n"
    for i, s in enumerate(suggestions[-10:], 1):  # Показываем последние 10
        text += f"{i}. 📅 {s['date']}\n"
        text += f"   💡 {s['text'][:100]}"
        if len(s['text']) > 100:
            text += "..."
        text += "\n\n"

    if len(suggestions) > 10:
        text += f"*Показаны последние 10 из {len(suggestions)}*\n"

    await update.message.reply_text(text, parse_mode='Markdown')


# /mystats - моя статистика
async def my_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    suggestions_count = len(user_data['suggestions'].get(user_id, []))
    warnings_count = user_data['warnings'].get(user_id, 0)
    rating = user_data['rating'].get(user_id, 0)

    stats_text = (
        f"📊 **СТАТИСТИКА {update.effective_user.first_name}**\n\n"
        f"📝 Предложено идей: **{suggestions_count}**\n"
        f"⚠️ Предупреждений: **{warnings_count}/3**\n"
        f"⭐ Рейтинг активности: **{rating}**\n\n"
        f"🚗 **Статус:** {'✅ Активен' if rating > 0 else '⚪ Малоактивен'}"
    )

    await update.message.reply_text(stats_text, parse_mode='Markdown')


# /globalstats - общая статистика
async def global_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    total_suggestions = sum(len(s) for s in user_data['suggestions'].values())
    total_users = len(user_data['suggestions'])
    total_warnings = sum(user_data['warnings'].values())

    # Топ-3 активных пользователей
    top_users = sorted(user_data['rating'].items(), key=lambda x: x[1], reverse=True)[:3]

    stats_text = "📊 **ОБЩАЯ СТАТИСТИКА БАНКА ИДЕЙ**\n\n"
    stats_text += f"📝 Всего идей: **{total_suggestions}**\n"
    stats_text += f"👥 Участников: **{total_users}**\n"
    stats_text += f"⚠️ Всего предупреждений: **{total_warnings}**\n\n"
    stats_text += "**🏆 ТОП-3 АКТИВНЫХ:**\n"

    for i, (user_id, rating) in enumerate(top_users, 1):
        stats_text += f"{i}. ID {user_id} — {rating} ⭐\n"

    await update.message.reply_text(stats_text, parse_mode='Markdown')


# /rating - рейтинг участников
async def rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Сортируем пользователей по рейтингу
    sorted_users = sorted(user_data['rating'].items(), key=lambda x: x[1], reverse=True)

    text = "🏆 **РЕЙТИНГ УЧАСТНИКОВ**\n\n"

    for i, (user_id, rating) in enumerate(sorted_users[:15], 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "📌"
        text += f"{medal} {i}. ID {user_id} — {rating} ⭐\n"

    await update.message.reply_text(text, parse_mode='Markdown')


# /report - пожаловаться
async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    report_text = (
        "📢 **ПОЖАЛОВАТЬСЯ НА НАРУШИТЕЛЯ**\n\n"
        "**Как пожаловаться:**\n"
        "1. Напиши @weekzq в личку\n"
        "2. Укажи, кто нарушил (имя или ссылка)\n"
        "3. Опиши, что произошло\n\n"
        "📌 Жалоба будет рассмотрена в течение 24 часов"
    )

    await update.message.reply_text(report_text, parse_mode='Markdown')


# /admins - контакты админов
async def admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admins_text = (
        "👮‍♂️ **АДМИНИСТРАТОРЫ ГРУППЫ**\n\n"
        "**Главный администратор:**\n"
        "• @weekzq — создатель канала\n\n"
        "**По вопросам:**\n"
        "✅ Предложить идею — /suggest\n"
        "⚠️ Пожаловаться — /report\n"
        "❓ Помощь — /help\n\n"
        "📢 Пишите в личные сообщения!"
    )

    await update.message.reply_text(admins_text, parse_mode='Markdown')


# ---------- ОБРАБОТЧИКИ СООБЩЕНИЙ ----------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка всех текстовых сообщений"""
    user_id = update.effective_user.id
    text = update.message.text

    # Игнорируем команды
    if text.startswith('/'):
        return

    # Проверка на спам
    if check_for_spam(text):
        await update.message.delete()

        # Увеличиваем счётчик предупреждений
        user_data['warnings'][user_id] += 1
        warnings = user_data['warnings'][user_id]

        if warnings >= 3:
            try:
                await context.bot.ban_chat_member(GROUP_ID, user_id)
                await update.message.reply_text(
                    f"⛔ Пользователь {update.effective_user.first_name} забанен за спам!"
                )
            except:
                pass
        elif warnings >= 2:
            await update.message.reply_text(
                f"⚠️ {update.effective_user.first_name}, это 2-е предупреждение! "
                f"Ещё одно — бан."
            )
        else:
            await update.message.reply_text(
                f"⚠️ {update.effective_user.first_name}, ссылки запрещены! "
                f"Предупреждение {warnings}/3"
            )
        return

    # Если пользователь в режиме предложения идеи
    if context.user_data.get('awaiting_suggestion'):
        # Сохраняем идею
        suggestion = {
            'text': text,
            'date': datetime.datetime.now().strftime('%d.%m.%Y %H:%M'),
            'user_id': user_id,
            'user_name': update.effective_user.first_name
        }

        user_data['suggestions'][user_id].append(suggestion)
        user_data['rating'][user_id] += 5  # +5 к рейтингу за идею

        # Отправляем подтверждение
        keyboard = [[InlineKeyboardButton("📋 Мои идеи", callback_data='mysuggestions')]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "✅ **ИДЕЯ ПРИНЯТА!**\n\n"
            "Спасибо за вклад в развитие канала! 🚗💡\n\n"
            "🔹 Твоя идея будет рассмотрена\n"
            "🔹 Лучшие идеи попадут в эфир\n"
            "🔹 +5 ⭐ к рейтингу активности\n\n"
            "Посмотреть свои идеи: /mysuggestions",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

        # Уведомление админам (можно отправить в группу)
        try:
            await context.bot.send_message(
                chat_id=GROUP_ID,
                text=f"💡 Новая идея от {update.effective_user.first_name}!\n\n{text[:200]}"
            )
        except:
            pass

        context.user_data['awaiting_suggestion'] = False
        return

    # Если сообщение в группе и не спам - просто добавляем рейтинг
    if update.message.chat.type in ['group', 'supergroup']:
        user_data['rating'][user_id] += 1


# ---------- ОБРАБОТЧИК КНОПОК (ИСПРАВЛЕННЫЙ) ----------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий на инлайн-кнопки"""
    query = update.callback_query
    await query.answer()

    if query.data == 'rules':
        await query.message.reply_text(
            "📏 **ПРАВИЛА ГРУППЫ «БАНК ИДЕЙ»**\n\n"
            "1️⃣ **Не спамить**\n"
            "   • Никакой рекламы и ссылок\n"
            "   • Только обсуждение идей\n\n"
            "2️⃣ **Уважать друг друга**\n"
            "   • Без оскорблений и хамства\n\n"
            "3️⃣ **Только автотематика**\n"
            "   • Предлагаем идеи про машины\n\n"
            "🔴 Нарушения = предупреждение или бан",
            parse_mode='Markdown'
        )

    elif query.data == 'help':
        await query.message.reply_text(
            "🆘 **ПОМОЩЬ**\n\n"
            "Команды бота:\n"
            "• /start — приветствие\n"
            "• /rules — правила группы\n"
            "• /suggest — предложить идею\n"
            "• /mysuggestions — мои идеи\n"
            "• /mystats — моя статистика\n"
            "• /report — жалоба\n"
            "• /admins — контакты админов",
            parse_mode='Markdown'
        )

    elif query.data == 'suggest':
        await query.message.reply_text(
            "💡 **ПРЕДЛОЖИТЬ ИДЕЮ**\n\n"
            "Напиши свою идею в следующем сообщении.\n\n"
            "Формат:\n"
            "```\nМарка и модель: ...\n"
            "Тема: ...\n"
            "Детали: ...\n```\n\n"
            "✅ Жду твою идею!",
            parse_mode='Markdown'
        )
        context.user_data['awaiting_suggestion'] = True

    elif query.data == 'mystats':
        user_id = query.from_user.id
        suggestions_count = len(user_data['suggestions'].get(user_id, []))
        warnings_count = user_data['warnings'].get(user_id, 0)
        rating = user_data['rating'].get(user_id, 0)

        await query.message.reply_text(
            f"📊 **СТАТИСТИКА {query.from_user.first_name}**\n\n"
            f"📝 Предложено идей: **{suggestions_count}**\n"
            f"⚠️ Предупреждений: **{warnings_count}/3**\n"
            f"⭐ Рейтинг активности: **{rating}**",
            parse_mode='Markdown'
        )

    elif query.data == 'mysuggestions':
        user_id = query.from_user.id
        suggestions = user_data['suggestions'].get(user_id, [])

        if not suggestions:
            await query.message.reply_text(
                "📭 **У тебя пока нет идей.**\n\n"
                "Хочешь предложить? Напиши /suggest"
            )
            return

        text = "📋 **МОИ ПРЕДЛОЖЕННЫЕ ИДЕИ:**\n\n"
        for i, s in enumerate(suggestions[-10:], 1):
            text += f"{i}. 📅 {s['date']}\n"
            text += f"   💡 {s['text'][:100]}..."
            text += "\n\n"

        await query.message.reply_text(text, parse_mode='Markdown')


# ---------- ОБРАБОТЧИК НОВЫХ УЧАСТНИКОВ ----------
async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Приветствие новых участников"""
    for member in update.message.new_chat_members:
        if member.id != context.bot.id:  # Не приветствуем самого бота
            welcome_text = (
                f"👋 **ДОБРО ПОЖАЛОВАТЬ, {member.first_name}!**\n\n"
                "Рады видеть тебя в группе **Банк идей** AUTO LIFE! 🚗\n\n"
                "📌 **Что делать:**\n"
                "• Ознакомься с правилами: /rules\n"
                "• Предложи идею: /suggest\n"
                "• Посмотри статистику: /globalstats\n\n"
                "🤖 Я — бот-хранитель порядка, всегда помогу!"
            )

            await update.message.reply_text(welcome_text, parse_mode='Markdown')

            # +10 к рейтингу за вступление
            user_data['rating'][member.id] += 10


# ---------- ЗАПУСК БОТА ----------
def main():
    # Создаём приложение
    application = Application.builder().token(API_TOKEN).build()

    # Регистрируем команды
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("rules", rules))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("suggest", suggest))
    application.add_handler(CommandHandler("mysuggestions", my_suggestions))
    application.add_handler(CommandHandler("mystats", my_stats))
    application.add_handler(CommandHandler("globalstats", global_stats))
    application.add_handler(CommandHandler("rating", rating))
    application.add_handler(CommandHandler("report", report))
    application.add_handler(CommandHandler("admins", admins))

    # Регистрируем обработчики сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_new_member))

    # Регистрируем обработчик кнопок
    application.add_handler(CallbackQueryHandler(button_handler))

    # Запускаем бота
    print("=" * 50)
    print("🚗 БОТ-АДМИНИСТРАТОР AUTO LIFE ЗАПУЩЕН!")
    print("=" * 50)
    print("📋 Доступные команды:")
    print("• /start - Главное меню")
    print("• /suggest - Предложить идею")
    print("• /mysuggestions - Мои идеи")
    print("• /mystats - Моя статистика")
    print("• /globalstats - Общая статистика")
    print("• /rating - Рейтинг участников")
    print("• /rules - Правила")
    print("• /help - Помощь")
    print("• /report - Пожаловаться")
    print("=" * 50)

    application.run_polling()


if __name__ == '__main__':
    main()