
#!/bin/bash
set -e

echo "🚀 Запуск Telegram Music Bot в Docker"
echo "======================================"

# Проверка что образ собран
if ! docker images | grep -q "telegram-music-bot"; then
    echo "❌ Docker образ не найден. Сначала выполните ./docker-build.sh"
    exit 1
fi

# Остановка существующих контейнеров
if docker ps -a | grep -q "telegram-music-bot"; then
    echo "🛑 Останавливаю существующий контейнер..."
    docker-compose down
fi

# Запуск
echo "▶️  Запускаю бота..."
docker-compose up -d

echo ""
echo "✅ Бот запущен!"
echo ""
echo "Полезные команды:"
echo "  Просмотр логов:  docker-compose logs -f"
echo "  Остановка:       docker-compose down"
echo "  Перезапуск:      docker-compose restart"
echo "  Статус:          docker-compose ps"
