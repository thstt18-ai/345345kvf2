
#!/bin/bash

echo "=== Установка Telegram Music Bot ==="

# Проверяем наличие Docker
if ! command -v docker &> /dev/null; then
    echo "Docker не установлен. Устанавливаю Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
fi

# Проверяем наличие docker-compose
if ! command -v docker-compose &> /dev/null; then
    echo "Docker Compose не установлен. Устанавливаю..."
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
fi

# Создаем .env файл если его нет
if [ ! -f .env ]; then
    echo "Создаю .env файл из примера..."
    cp .env.example .env
    echo ""
    echo "⚠️  ВАЖНО: Отредактируйте файл .env и добавьте ваши токены!"
    echo "   nano .env"
    echo ""
fi

# Проверяем vk_tokens.txt
if [ ! -f vk_tokens.txt ]; then
    echo "Создаю vk_tokens.txt..."
    touch vk_tokens.txt
    echo ""
    echo "⚠️  ВАЖНО: Добавьте VK токены в файл vk_tokens.txt"
    echo "   nano vk_tokens.txt"
    echo ""
fi

echo "=== Сборка Docker образа ==="
docker-compose build

echo ""
echo "=== Установка завершена! ==="
echo ""
echo "Для запуска бота используйте:"
echo "  docker-compose up -d"
echo ""
echo "Для просмотра логов:"
echo "  docker-compose logs -f"
echo ""
echo "Для остановки:"
echo "  docker-compose down"
echo ""
