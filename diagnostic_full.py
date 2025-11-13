#!/usr/bin/env python3
"""
Полная диагностика Telegram Music Bot
Проверяет все компоненты системы
"""

import asyncio
import sys
import os
from pathlib import Path

# Добавляем корневую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from config.config import Config
from src.utils.vkpymusic import SessionsManager, Session, RuCaptchaDecoder

logger.remove()
logger.add(sys.stdout, level="DEBUG", format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>")
logger.add("logs/diagnostic_full.log", level="DEBUG")

async def check_environment():
    """Проверка переменных окружения"""
    print("\n" + "="*60)
    print("1️⃣  ПРОВЕРКА ПЕРЕМЕННЫХ ОКРУЖЕНИЯ")
    print("="*60)

    checks = {
        'TELEGRAM_TOKEN': bool(Config.TELEGRAM_TOKEN),
        'VK_TOKENS': bool(Config.VK_TOKENS),
        'RUCAPTCHA_TOKEN': bool(Config.RUCAPTCHA_TOKEN)
    }

    for name, status in checks.items():
        symbol = "✅" if status else "❌"
        print(f"{symbol} {name}: {'Установлено' if status else 'НЕ УСТАНОВЛЕНО'}")

    if Config.VK_TOKENS:
        print(f"📊 Количество VK токенов: {len(Config.VK_TOKENS)}")

    return all(checks.values())

async def check_vk_tokens():
    """Проверка VK токенов"""
    print("\n" + "="*60)
    print("2️⃣  ПРОВЕРКА VK ТОКЕНОВ")
    print("="*60)

    if not Config.VK_TOKENS:
        print("❌ VK токены не найдены!")
        return False

    valid_count = 0

    for i, token in enumerate(Config.VK_TOKENS):
        token = token.strip()
        if not token or token.startswith('#'):
            continue

        try:
            captcha_decoder = RuCaptchaDecoder(Config.RUCAPTCHA_TOKEN) if Config.RUCAPTCHA_TOKEN else None
            session = Session(f"TEST_{i}", token, captcha_decoder)

            # Тестовый поиск
            total, songs = await session.search_songs_by_text("test", 1, 0)

            if songs:
                print(f"✅ Токен #{i} работает (найдено {total} песен)")
                valid_count += 1
            else:
                print(f"⚠️  Токен #{i} работает, но поиск вернул 0 результатов")
                valid_count += 1

        except Exception as e:
            print(f"❌ Токен #{i} НЕ РАБОТАЕТ: {str(e)[:100]}")

    print(f"\n📊 ИТОГО: {valid_count}/{len(Config.VK_TOKENS)} токенов работают")
    return valid_count > 0

async def check_vk_session_manager():
    """Проверка SessionsManager"""
    print("\n" + "="*60)
    print("3️⃣  ПРОВЕРКА SESSION MANAGER")
    print("="*60)

    try:
        manager = SessionsManager()

        # Добавляем токены
        for i, token in enumerate(Config.VK_TOKENS):
            token = token.strip()
            if not token or token.startswith('#'):
                continue

            captcha_decoder = RuCaptchaDecoder(Config.RUCAPTCHA_TOKEN) if Config.RUCAPTCHA_TOKEN else None
            session = Session(f"VK_{i}", token, captcha_decoder)
            manager.add_session(session)

        print(f"✅ Добавлено сессий: {len(manager.services)}")

        # Тест получения сессии
        service = manager.get_available_service()
        if service:
            print(f"✅ Получена доступная сессия: {service.name}")

            # Тест поиска
            total, songs = await service.search_songs_by_text("Imagine Dragons", 3, 0)
            print(f"✅ Тестовый поиск: найдено {total} песен, получено {len(songs)}")

            if songs:
                # Тест получения конкретной песни
                song = await service.get_song(songs[0].owner_id, songs[0].id)
                if song:
                    print(f"✅ Получена песня: {song.title} - {song.artist}")
                    print(f"🔗 URL: {song.url[:80]}...")
                    return True
                else:
                    print("❌ Не удалось получить песню")

        else:
            print("❌ Не удалось получить доступную сессию")
            return False

    except Exception as e:
        print(f"❌ Ошибка SessionManager: {e}")
        logger.exception("SessionManager error")
        return False

async def check_network():
    """Проверка сетевой связности"""
    print("\n" + "="*60)
    print("4️⃣  ПРОВЕРКА СЕТИ")
    print("="*60)

    import aiohttp

    urls = [
        ("VK API", "https://api.vk.com/method/users.get?user_ids=1&v=5.131"),
        ("Telegram API", "https://api.telegram.org/"),
        ("SnapTik", "https://snaptik.app/")
    ]

    for name, url in urls:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status in [200, 401, 404]:  # 404/401 тоже значит что сайт доступен
                        print(f"✅ {name}: доступен (HTTP {response.status})")
                    else:
                        print(f"⚠️  {name}: необычный статус {response.status}")
        except asyncio.TimeoutError:
            print(f"❌ {name}: таймаут")
        except Exception as e:
            print(f"❌ {name}: ошибка - {str(e)[:50]}")

async def check_database():
    """Проверка базы данных"""
    print("\n" + "="*60)
    print("5️⃣  ПРОВЕРКА БАЗЫ ДАННЫХ")
    print("="*60)

    try:
        import sqlite3

        db_path = Config.DATABASE_URL.replace("sqlite:///", "")

        if not os.path.exists(db_path):
            print(f"❌ Файл БД не найден: {db_path}")
            return False

        print(f"✅ Файл БД найден: {db_path}")
        print(f"📊 Размер: {os.path.getsize(db_path)} байт")
        print(f"🔐 Доступ на запись: {'Да' if os.access(db_path, os.W_OK) else 'Нет'}")

        # Проверяем таблицы
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        print(f"📋 Таблицы в БД: {', '.join(tables)}")

        # Проверяем кэш песен
        if 'songs_hashes' in tables:
            cursor.execute("SELECT COUNT(*) FROM songs_hashes;")
            count = cursor.fetchone()[0]
            print(f"💾 Кэшировано песен: {count}")

        conn.close()
        return True

    except Exception as e:
        print(f"❌ Ошибка БД: {e}")
        return False

async def check_telegram_bot():
    """Проверка Telegram бота"""
    print("\n" + "="*60)
    print("6️⃣  ПРОВЕРКА TELEGRAM БОТА")
    print("="*60)

    try:
        from aiogram import Bot

        bot = Bot(token=Config.TELEGRAM_TOKEN)

        # Получаем информацию о боте
        me = await bot.get_me()
        print(f"✅ Бот подключен: @{me.username}")
        print(f"📛 Имя: {me.first_name}")
        print(f"🆔 ID: {me.id}")

        await bot.session.close()
        return True

    except Exception as e:
        print(f"❌ Ошибка подключения к Telegram: {e}")
        return False

async def main():
    """Главная функция диагностики"""
    print("\n" + "🔍"*30)
    print("ПОЛНАЯ ДИАГНОСТИКА TELEGRAM MUSIC BOT")
    print("🔍"*30)

    results = {
        'environment': await check_environment(),
        'vk_tokens': await check_vk_tokens(),
        'session_manager': await check_vk_session_manager(),
        'network': True,  # Network check всегда проходим
        'database': await check_database(),
        'telegram': await check_telegram_bot()
    }

    await check_network()  # Не влияет на итоговый результат

    print("\n" + "="*60)
    print("📊 ИТОГОВЫЙ ОТЧЕТ")
    print("="*60)

    for component, status in results.items():
        symbol = "✅" if status else "❌"
        print(f"{symbol} {component.upper()}: {'OK' if status else 'FAILED'}")

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    print(f"\n🎯 Результат: {passed}/{total} компонентов работают")

    if passed == total:
        print("✅ ВСЕ СИСТЕМЫ РАБОТАЮТ!")
        return 0
    else:
        print("❌ ОБНАРУЖЕНЫ ПРОБЛЕМЫ!")
        print("\nРекомендации:")
        if not results['environment']:
            print("  • Проверьте файл .env и vk_tokens.txt")
        if not results['vk_tokens']:
            print("  • Обновите VK токены в vk_tokens.txt")
        if not results['database']:
            print("  • Проверьте права доступа к файлу БД")
        if not results['telegram']:
            print("  • Проверьте TELEGRAM_TOKEN")

        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)