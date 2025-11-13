
# Инструкция по развертыванию бота на SSH сервере

## Требования

- Ubuntu/Debian сервер с SSH доступом
- Python 3.11 (опционально, если используете Docker)
- Docker и Docker Compose (рекомендуется)

## Вариант 1: Развертывание через Docker (рекомендуется)

### Шаг 1: Загрузите проект на сервер

```bash
# Через Git
git clone your-repository-url
cd telegram-music-bot

# Или загрузите архив и распакуйте
scp telegram-music-bot.tar.gz user@server:/path/
ssh user@server
cd /path/
tar -xzf telegram-music-bot.tar.gz
cd telegram-music-bot
```

### Шаг 2: Настройте переменные окружения

```bash
# Скопируйте пример
cp .env.example .env

# Отредактируйте файл
nano .env
```

Заполните обязательные переменные:
- `BOT_TOKEN` - токен от @BotFather
- `ADMIN_IDS` - ваш Telegram ID (узнать у @userinfobot)

### Шаг 3: Добавьте VK токены

```bash
nano vk_tokens.txt
```

Добавьте хотя бы один VK токен (каждый с новой строки).

**Проверьте токены перед запуском:**

```bash
python3 check_vk_tokens.py
```

Этот скрипт проверит каждый токен и покажет, какие из них работают.

### Шаг 4: Запустите установку

```bash
chmod +x install.sh
./install.sh
```

### Шаг 5: Запустите бота

```bash
# Запуск в фоновом режиме
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down

# Перезапуск
docker-compose restart
```

## Вариант 2: Установка без Docker

### Шаг 1: Установите Python 3.11

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3-pip
```

### Шаг 2: Установите системные зависимости

```bash
sudo apt install -y \
    ffmpeg \
    git \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libpango-1.0-0 \
    libcairo2
```

### Шаг 3: Установите Python зависимости

```bash
pip3 install -r requirements.txt
```

### Шаг 4: Установите Playwright браузеры

```bash
playwright install chromium
playwright install-deps chromium
```

### Шаг 5: Настройте .env и vk_tokens.txt

```bash
cp .env.example .env
nano .env
nano vk_tokens.txt
```

### Шаг 6: Запустите бота

```bash
# Обычный запуск
python3 main.py

# Запуск в фоне через screen
screen -S telegram-bot
python3 main.py
# Нажмите Ctrl+A, затем D для отключения

# Подключение к сессии
screen -r telegram-bot

# Запуск через systemd (рекомендуется)
# Создайте файл /etc/systemd/system/telegram-bot.service
```

## Настройка systemd сервиса

Создайте файл `/etc/systemd/system/telegram-bot.service`:

```ini
[Unit]
Description=Telegram Music Bot
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/telegram-music-bot
Environment="PATH=/usr/bin:/usr/local/bin"
ExecStart=/usr/bin/python3 main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Затем:

```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot
sudo systemctl status telegram-bot
```

## Проверка работы

1. Проверьте логи: `tail -f logs/logs.log`
2. Отправьте `/start` боту в Telegram
3. Попробуйте найти песню

## Решение проблем

### Бот не находит музыку

1. Проверьте VK токены: `cat vk_tokens.txt`
2. Проверьте логи: `docker-compose logs -f` или `tail -f logs/logs.log`
3. Убедитесь, что Playwright браузеры установлены

### TikTok не работает

Это известная проблема - сайт tmate.cc может менять структуру. Проверьте логи для деталей.

### Playwright ошибки

```bash
# Переустановите браузеры
playwright install chromium
playwright install-deps chromium
```

## Мониторинг

```bash
# Логи Docker
docker-compose logs -f

# Логи файловые
tail -f logs/logs.log

# Статус контейнера
docker-compose ps

# Использование ресурсов
docker stats
```
