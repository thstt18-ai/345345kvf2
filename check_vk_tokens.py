
#!/usr/bin/env python3
"""
Скрипт для проверки валидности VK токенов
"""
import asyncio
import sys

from config import Config
from src.utils.vkpymusic import Session, SessionsManager


async def check_token(token: str, index: int):
    """Проверяет один VK токен"""
    print(f"\n🔍 Проверка токена #{index}...")
    print(f"Токен: {token[:20]}...{token[-10:]}")
    
    try:
        session = Session(name=f"test_{index}", token_for_audio=token)
        manager = SessionsManager()
        manager.add_session(session)
        
        service = await manager.get_available_service()
        
        if service:
            # Пробуем найти тестовую песню
            count, songs = await service.search_songs_by_text(text="test", count=1)
            
            if songs:
                print(f"✅ Токен #{index} РАБОТАЕТ! Найдено песен: {count}")
                print(f"   Тестовая песня: {songs[0].title} - {songs[0].artist}")
                return True
            else:
                print(f"⚠️  Токен #{index} авторизован, но поиск не работает")
                return False
        else:
            print(f"❌ Токен #{index} НЕ РАБОТАЕТ - сервис недоступен")
            return False
            
    except Exception as e:
        print(f"❌ Токен #{index} ОШИБКА: {e}")
        return False


async def main():
    print("=" * 60)
    print("🔐 Проверка VK токенов")
    print("=" * 60)
    
    if not Config.VK_TOKENS:
        print("❌ Токены не найдены в vk_tokens.txt!")
        sys.exit(1)
    
    print(f"\n📊 Всего токенов для проверки: {len(Config.VK_TOKENS)}")
    
    valid_count = 0
    
    for i, token in enumerate(Config.VK_TOKENS):
        token = token.strip()
        if token and not token.startswith('#'):
            is_valid = await check_token(token, i)
            if is_valid:
                valid_count += 1
    
    print("\n" + "=" * 60)
    print(f"📊 ИТОГО:")
    print(f"   Всего токенов: {len(Config.VK_TOKENS)}")
    print(f"   Рабочих: {valid_count}")
    print(f"   Нерабочих: {len(Config.VK_TOKENS) - valid_count}")
    print("=" * 60)
    
    if valid_count == 0:
        print("\n❌ НИ ОДИН токен не работает! Обновите vk_tokens.txt")
        sys.exit(1)
    else:
        print(f"\n✅ Бот готов к работе ({valid_count} токенов)")


if __name__ == '__main__':
    asyncio.run(main())
