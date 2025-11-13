
from aiogram import Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import Command
from aiogram.types import Message, CallbackQuery

from config import i18n
from src.database import users
from src.keyboards.user import UserKeyboards
from src.messages.user import UserMessages
from src.misc.callback_data import LanguageChoiceCallback
from src.utils import logger


async def handle_language_command(message: Message):
    """Команда /lang - выбор языка"""
    await message.answer(
        text=UserMessages.get_choose_language(),
        reply_markup=UserKeyboards.get_languages_markup(),
        parse_mode='HTML'
    )


async def handle_language_choice_callback(
    callback: CallbackQuery, callback_data: LanguageChoiceCallback, state: FSMContext
):
    """Обработка выбора языка"""
    user_id = callback.from_user.id
    lang_code = callback_data.lang_code

    logger.info(f"🌐 Пользователь {user_id} меняет язык на: {lang_code}")

    try:
        # Обновляем в БД
        users.update_user_lang_code(user_id, lang_code)
        logger.debug(f"💾 Язык сохранен в БД для пользователя {user_id}")

        # Устанавливаем локаль
        i18n.ctx_locale.set(lang_code)
        logger.debug(f"✅ Локаль установлена: {lang_code}")

        await callback.answer("Язык изменен", show_alert=True)

        # Обновляем сообщение с подтверждением
        await callback.message.edit_text(
            text="✅ Язык успешно изменен!",
            reply_markup=None
        )

        logger.info(f"✅ Язык успешно изменен для пользователя {user_id} на {lang_code}")

    except Exception as e:
        logger.exception(f"❌ Ошибка при смене языка для пользователя {user_id}: {e}")
        await callback.answer("Ошибка при смене языка", show_alert=True)


def register_language_command_handler(dp: Dispatcher):
    """Регистрация обработчиков языка"""
    # Команда /lang
    dp.register_message_handler(handle_language_command, Command("lang"))

    # Выбор языка
    dp.register_callback_query_handler(
        handle_language_choice_callback, 
        LanguageChoiceCallback.filter(), 
        state='*'
    )
