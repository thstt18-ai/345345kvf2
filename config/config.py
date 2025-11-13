import os
from typing import Final, Optional

import redis
from dotenv import load_dotenv, find_dotenv

from .paths_config import PathsConfig
from src.middlewares.i18n import I18nMiddleware


load_dotenv(find_dotenv())


class Config:
    BOT_TOKEN: Final = os.getenv('BOT_TOKEN')
    TELEGRAM_TOKEN: Final = os.getenv('BOT_TOKEN')  # Alias для совместимости
    ADMIN_IDS: Final = [int(adm_id) for adm_id in os.getenv('ADMIN_IDS', '').strip().split(',')] if os.getenv('ADMIN_IDS') else []

    RUCAPTCHA_TOKEN = os.getenv('RUCAPTCHA_TOKEN', '')
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///data/bot.db')
    VK_TOKENS: list[str] = []
    
    # Настройки из settings
    SONGS_PER_PAGE: Final = 8
    MAX_SONG_PAGES_COUNT: Final = 10


try:
    with open('vk_tokens.txt', 'r') as file:
        for line in file:
            token = line.strip()
            if token and not token.startswith('#'):  # Игнорируем пустые строки и комментарии
                Config.VK_TOKENS.append(token)
except FileNotFoundError:
    pass  # Будет предупреждение в start_bot.py


i18n = I18nMiddleware(domain='messages', path=PathsConfig.LOCALES_DIR, default='ru')

redis_client: Optional[redis.StrictRedis] = None
try:
    redis_host = os.getenv('REDIS_HOST', 'localhost')
    redis_port = int(os.getenv('REDIS_PORT', '6379'))
    redis_client = redis.StrictRedis(host=redis_host, port=redis_port, db=0, socket_connect_timeout=2)
    redis_client.ping()
except Exception:
    redis_client = None
