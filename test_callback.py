
#!/usr/bin/env python3
"""
Тест обработки callback для кнопок песен
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from src.utils.vkpymusic import SessionsManager, Session, RuCaptchaDecoder
from config.config import Config

logger.add("logs/test_callback.log")llback.log", level="DEBUG")

async def test_song_callback():
    """Симуляция нажатия на кнопку песни"""
    
    print("=" * 60)
    print("🧪 ТЕСТ ОБРАБОТКИ CALLBACK")
    print("=" * 60)
    
    # Инициализируем SessionsManager
    manager = SessionsManager()
    
    for i, token in enumerate(Config.VK_TOKENS):
        token = token.strip()
        if not token or token.startswith('#'):
            continue
        
        captcha_decoder = RuCaptchaDecoder(Config.RUCAPTCHA_TOKEN) if Config.RUCAPTCHA_TOKEN else None
        session = Session(f"VK_{i}", token, captcha_decoder)
        manager.add_session(session)
    
    print(f"✅ Инициализировано {len(manager.services)} VK сессий\n")
    
    # Шаг 1: Поиск песни
    print("🔍 ШАГ 1: Поиск тестовой песни...")
    service = manager.get_available_service()
    
    if not service:
        print("❌ Нет доступных сервисов!")
        return False
    
    total, songs = await service.search_songs_by_text("Imagine Dragons", 3, 0)
    
    if not songs:
        print("❌ Поиск не вернул результатов!")
        return False
    
    print(f"✅ Найдено {total} песен, получено {len(songs)}")
    
    # Выбираем первую песню для теста
    test_song = songs[0]
    print(f"\n🎵 Тестовая песня:")
    print(f"   ID: {test_song.id}")
    print(f"   Owner ID: {test_song.owner_id}")
    print(f"   Название: {test_song.title}")
    print(f"   Исполнитель: {test_song.artist}")
    
    # Шаг 2: Симуляция callback
    print(f"\n📲 ШАГ 2: Симуляция нажатия на кнопку...")
    
    try:
        # Получаем сервис (как в реальном callback)
        service = manager.get_available_service()
        
        if not service:
            print("❌ Нет доступного сервиса!")
            return False
        
        print(f"✅ Используем сервис: {service.name}")
        
        # Получаем песню по ID (как в handle_show_song_callback)
        print(f"\n📡 ШАГ 3: Запрос песни {test_song.owner_id}_{test_song.id}...")
        
        song = await service.get_song(test_song.owner_id, test_song.id)
        
        if not song:
            print("❌ VK не вернул песню!")
            return False
        
        print(f"✅ Получена песня: {song.title} - {song.artist}")
        
        # Проверяем URL
        if not song.url:
            print("❌ URL песни пустой!")
            return False
        
        print(f"✅ URL песни: {song.url[:80]}...")
        
        # Шаг 4: Проверка доступности URL
        print(f"\n🌐 ШАГ 4: Проверка доступности файла...")
        
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                async with session.head(song.url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        content_length = response.headers.get('Content-Length', '0')
                        print(f"✅ Файл доступен, размер: {int(content_length)/(1024*1024):.2f} MB")
                    else:
                        print(f"⚠️  Необычный HTTP статус: {response.status}")
        except Exception as e:
            print(f"❌ Ошибка при проверке URL: {e}")
            return False
        
        print("\n" + "="*60)
        print("✅ ВСЕ ШАГИ CALLBACK РАБОТАЮТ КОРРЕКТНО!")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        logger.exception("Test callback failed")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_song_callback())
    sys.exit(0 if success else 1)
