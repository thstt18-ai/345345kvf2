
#!/bin/bash
set -e

echo "🐳 Сборка Docker образа для Telegram Music Bot"
echo "================================================"

# Проверка .env файла
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден, копирую из .env.example"
    cp .env.example .env
    echo "❗ ВАЖНО: Отредактируйте .env и добавьте ваши токены!"
    exit 1
fi

# Проверка vk_tokens.txt
if [ ! -f vk_tokens.txt ]; then
    echo "⚠️  Файл vk_tokens.txt не найден, создаю пустой"
    touch vk_tokens.txt
    echo "❗ ВАЖНО: Добавьте VK токены в vk_tokens.txt"
fi

# Создание необходимых директорий
mkdir -p logs data db_exports

# Сборка образа
echo "🔨 Собираю Docker образ..."
docker-compose build --no-cache

echo ""
echo "✅ Сборка завершена успешно!"
echo ""
echo "Для запуска используйте:"
echo "  docker-compose up -d"
echo ""
echo "Для просмотра логов:"
echo "  docker-compose logs -f"
