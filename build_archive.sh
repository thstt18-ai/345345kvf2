
#!/bin/bash

ARCHIVE_NAME="telegram-music-bot-$(date +%Y%m%d-%H%M%S).tar.gz"

echo "=== Создание архива для развертывания ==="

# Создаем временную директорию
TEMP_DIR="telegram-music-bot-deploy"
mkdir -p $TEMP_DIR

# Копируем необходимые файлы
echo "Копирование файлов..."

cp -r config $TEMP_DIR/
cp -r locales $TEMP_DIR/
cp -r src $TEMP_DIR/
cp main.py $TEMP_DIR/
cp requirements.txt $TEMP_DIR/
cp Dockerfile $TEMP_DIR/
cp docker-compose.yml $TEMP_DIR/
cp install.sh $TEMP_DIR/
cp .env.example $TEMP_DIR/
cp DEPLOY.md $TEMP_DIR/
cp README.md $TEMP_DIR/

# Создаем пустые файлы для токенов
touch $TEMP_DIR/vk_tokens.txt

# Создаем директории
mkdir -p $TEMP_DIR/logs
mkdir -p $TEMP_DIR/db_exports

# Делаем скрипты исполняемыми
chmod +x $TEMP_DIR/install.sh

# Создаем архив
echo "Создание архива $ARCHIVE_NAME..."
tar -czf $ARCHIVE_NAME $TEMP_DIR

# Удаляем временную директорию
rm -rf $TEMP_DIR

echo ""
echo "=== Архив создан: $ARCHIVE_NAME ==="
echo ""
echo "Размер: $(du -h $ARCHIVE_NAME | cut -f1)"
echo ""
echo "Для развертывания на сервере:"
echo "1. Загрузите архив: scp $ARCHIVE_NAME user@server:/path/"
echo "2. Подключитесь: ssh user@server"
echo "3. Распакуйте: tar -xzf $ARCHIVE_NAME"
echo "4. Перейдите: cd $TEMP_DIR"
echo "5. Следуйте инструкциям в DEPLOY.md"
echo ""
