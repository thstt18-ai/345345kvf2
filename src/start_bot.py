import asyncio

from aiocron import crontab
from aiogram import executor

from src.middlewares.throttling import ThrottlingMiddleware
from src.set_bot_commands import set_bot_commands
from src.utils.update_songs_catalog import run_periodic_catalog_updates
from src.handlers import register_all_handlers
from src.filters import register_all_filters
from src.database import register_models
from src.create_bot import bot, dp
from config import Config, i18n
from src.utils import logger
from src.utils.vkpymusic import RuCaptchaDecoder, SessionsManager, Session


async def on_startup(_):
    # Запуск базы данных
    register_models()

    # Установка команд бота
    await set_bot_commands(bot=bot)

    # Регистрация middlewares
    dp.middleware.setup(i18n)
    dp.middleware.setup(ThrottlingMiddleware())

    # Регистрация фильтров
    register_all_filters(dp)

    # Регистрация хэндлеров
    register_all_handlers(dp)

    # Авторизация в ВК
    manager = SessionsManager()
    captcha_decoder = RuCaptchaDecoder(rucaptcha_token=Config.RUCAPTCHA_TOKEN)
    
    if not Config.VK_TOKENS:
        logger.warning("⚠️  VK токены не найдены в vk_tokens.txt! Бот не сможет искать музыку.")
    else:
        logger.info(f"📥 Загружено VK токенов: {len(Config.VK_TOKENS)}")
        valid_sessions = 0
        
        for n, token in enumerate(Config.VK_TOKENS):
            if token.strip():
                try:
                    vk_session = Session(name=f"VK_{n}", token_for_audio=token.strip(), captcha_decoder=captcha_decoder)
                    manager.add_session(vk_session)
                    
                    # Проверяем, что сессия работает
                    test_service = await manager.get_available_service()
                    if test_service:
                        valid_sessions += 1
                        logger.info(f"✅ VK токен #{n} успешно добавлен")
                    else:
                        logger.warning(f"⚠️  VK токен #{n} добавлен, но может быть невалиден")
                        
                except Exception as e:
                    logger.error(f"❌ Ошибка при добавлении VK токена #{n}: {e}")
        
        if valid_sessions == 0:
            logger.error("❌ НИ ОДИН VK токен не работает! Проверьте их валидность!")
        else:
            logger.info(f"✅ Активных VK сессий: {valid_sessions}")

    # Обновление каталогов песен. Первое обновление сразу при запуске бота, следующие - в 00:15
    asyncio.create_task(run_periodic_catalog_updates())
    cron = crontab('15 0 * * *', func=run_periodic_catalog_updates, start=False)
    cron.start()

    logger.info('Бот запущен!')


async def on_shutdown(_):
    logger.info('Бот остановлен')


def start_bot():
    try:
        executor.start_polling(dispatcher=dp, on_startup=on_startup, on_shutdown=on_shutdown, skip_updates=True)
    except Exception as e:
        logger.exception(e)
