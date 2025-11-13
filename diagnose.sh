
#!/bin/bash

echo "=== 🔍 Диагностика Telegram Music Bot ==="
echo ""

echo "1️⃣ Проверка Python версии:"
python3 --version
echo ""

echo "2️⃣ Проверка установленных пакетов:"
pip3 list | grep -E "(aiogram|playwright|shazamio)"
echo ""

echo "3️⃣ Проверка Playwright браузеров:"
playwright --version 2>/dev/null || echo "⚠️  Playwright CLI не найден"
ls ~/.cache/ms-playwright 2>/dev/null || echo "⚠️  Браузеры Playwright не установлены"
echo ""

echo "4️⃣ Проверка переменных окружения:"
if [ -f .env ]; then
    echo "✅ Файл .env найден"
    grep -v "^#" .env | grep "BOT_TOKEN" > /dev/null && echo "✅ BOT_TOKEN установлен" || echo "❌ BOT_TOKEN отсутствует"
else
    echo "❌ Файл .env не найден"
fi
echo ""

echo "5️⃣ Проверка VK токенов:"
if [ -f vk_tokens.txt ]; then
    TOKEN_COUNT=$(grep -v "^#" vk_tokens.txt | grep -v "^$" | wc -l)
    echo "✅ Файл vk_tokens.txt найден"
    echo "📊 Токенов в файле: $TOKEN_COUNT"
    
    if [ $TOKEN_COUNT -eq 0 ]; then
        echo "⚠️  ВНИМАНИЕ: Нет VK токенов!"
    fi
else
    echo "❌ Файл vk_tokens.txt не найден"
fi
echo ""

echo "6️⃣ Проверка логов:"
if [ -f logs/logs.log ]; then
    echo "📄 Последние 10 строк лога:"
    tail -n 10 logs/logs.log
else
    echo "⚠️  Лог файл не найден"
fi
echo ""

echo "=== ✅ Диагностика завершена ==="
echo ""
echo "Для проверки VK токенов запустите:"
echo "  python3 check_vk_tokens.py"
echo ""
