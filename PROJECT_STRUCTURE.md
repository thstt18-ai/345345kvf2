
# Структура проекта Telegram Music Bot

## Общее описание
Telegram бот для поиска и скачивания музыки из ВКонтакте с поддержкой распознавания музыки из медиа-файлов и TikTok.

---

## Основные компоненты

### 1. Точка входа: `main.py`
**Функция:** `main()`
- **Назначение:** Запуск бота
- **Действия:**
  - Инициализация логгера
  - Вызов функции запуска бота

---

### 2. Запуск бота: `src/start_bot.py`

#### Функция: `on_startup(_)`
**Назначение:** Действия при запуске бота
**Логика:**
1. Регистрация моделей базы данных
2. Установка команд бота
3. Настройка middleware (i18n, throttling)
4. Регистрация фильтров и обработчиков
5. **Инициализация VK сессий:**
   - Загрузка токенов из `Config.VK_TOKENS`
   - Создание объектов `Session` для каждого токена
   - Добавление сессий в `SessionsManager`
   - Проверка валидности токенов
6. Запуск периодического обновления каталогов песен

#### Функция: `on_shutdown(_)`
**Назначение:** Действия при остановке бота

#### Функция: `start_bot()`
**Назначение:** Запуск polling-режима бота

---

## Модуль работы с VK: `src/utils/vkpymusic/`

### 3. Менеджер сессий: `SessionsManager.py`

#### Класс: `SessionsManager` (Singleton)
**Атрибуты:**
- `services: dict[str, Session]` - словарь активных VK сессий
- `service_cache: TTLCache` - кэш использования сессий (TTL=1.5 сек)

#### Функция: `add_session(session: Session)`
**Назначение:** Добавление VK сессии в пул
**Логика:**
- Проверка уникальности имени сессии
- Добавление в словарь `services`

#### Функция: `get_available_service() -> Session`
**Назначение:** Получение доступной VK сессии
**Логика:**
1. Проверка наличия сессий
2. Разделение на:
   - `not_used` - неиспользованные сессии
   - `not_exceeded` - сессии с счетчиком < 3
3. Если все заняты → ожидание 1 сек
4. Приоритет: неиспользованные → наименее загруженные
5. Инкремент счетчика использования
6. Возврат сессии

---

### 4. VK сессия: `Session.py`

#### Класс: `Session`
**Атрибуты:**
- `name: str` - имя сессии
- `__token: str` - токен VK Audio API
- `captcha_decoder: BaseCaptchaDecoder` - декодер капчи

#### Функция: `__get_response_content(method: str, params: dict) -> dict`
**Назначение:** Базовый запрос к VK Audio API
**Логика:**
1. Формирование URL: `https://api.vk.com/method/audio.{method}`
2. Добавление обязательных параметров (токен, версия API)
3. POST запрос через aiohttp
4. **Обработка капчи:**
   - Если ошибка "Captcha needed"
   - Получение `captcha_sid` и `captcha_img`
   - Вызов `captcha_decoder.get_captcha_key()`
   - Повторный запрос с решением капчи
5. Возврат JSON ответа

#### Функция: `search_songs_by_text(text: str, count: int, offset: int) -> tuple[int, List[Song]]`
**Назначение:** Поиск песен по тексту
**Логика:**
1. Формирование параметров поиска
2. Вызов `__search()` → `__get_response_content()`
3. Парсинг ответа через `__fetch_songs_from_response()`
4. Логирование результатов
5. Возврат: (общее количество, список объектов `Song`)

#### Функция: `get_song(owner_id: int, audio_id: int) -> Song | None`
**Назначение:** Получение конкретной песни
**Параметры:** `audios="{owner_id}_{audio_id}"`
**Возврат:** Объект `Song` или `None`

---

## Обработчики пользовательских запросов

### 5. Поиск музыки: `src/handlers/user/search_song.py`

#### Функция: `handle_text_message(message: Message)`
**Назначение:** Обработка текстового запроса на поиск музыки
**Логика (пошаговая):**
1. **ШАГ 1:** Получение текста запроса
2. **ШАГ 2:** `service = SessionsManager().get_available_service()`
3. **ШАГ 3:** Проверка наличия сервиса
4. **ШАГ 4:** `founded_count, songs = service.search_songs_by_text(message.text)`
5. **ШАГ 5:** Расчет количества страниц
6. **ШАГ 6:** Формирование клавиатуры `UserKeyboards.get_found_songs()`
7. **ШАГ 7:** Отправка результатов пользователю

**Обработка ошибок:**
- Нет доступных сервисов → отправка уведомления
- Песни не найдены → сообщение об ошибке
- Исключения → логирование + уведомление в админ-чат

#### Функция: `handle_show_song_callback(callback: CallbackQuery, callback_data: SongCallback)`
**Назначение:** Отправка аудиофайла пользователю
**Логика:**
1. Получение `song_id` и `owner_id` из callback_data
2. **Проверка кэша:** `songs_hashes.get_song_file_id()`
3. **Если в кэше:**
   - Использование сохраненного `file_id`
4. **Если нет в кэше:**
   - Получение сервиса
   - Вызов `service.get_song(owner_id, song_id)`
   - Создание `InputFile.from_url(song.url)`
5. Отправка через `send_audio_message()`
6. **Сохранение в кэш:** `songs_hashes.save_song_if_not_hashed()`
7. Отправка рекламы

---

### 6. Смена языка: `src/handlers/user/language_choice.py`

#### Функция: `handle_language_choice_callback(callback: CallbackQuery, callback_data: LanguageChoiceCallback, state: FSMContext)`
**Назначение:** Обработка выбора языка
**Логика:**
1. Получение `lang_code` из callback_data
2. **Обновление в БД:** `users.update_user_lang_code()`
3. **Установка локали:** `i18n.ctx_locale.set(lang_code)`
4. Отправка подтверждения

---

## Модуль TikTok

### 7. TikTok API: `src/utils/tiktok_api.py`

#### Функция: `get_tiktok_download_link(link: str) -> str | None`
**Назначение:** Получение ссылки на скачивание TikTok видео
**Логика:**
1. **Используемый сервис:** SnapTik.app
2. **URL API:** `https://snaptik.app/abc2.php`
3. **POST запрос:** с параметрами `url`, `lang='ru'`
4. **Парсинг HTML:**
   - BeautifulSoup поиск тегов `<a class="download-file">`
   - Альтернативный поиск по `href` содержащим "download"
5. Возврат первой ссылки (без водяного знака)

**Обработка ошибок:**
- Статус != 200 → None
- Ссылки не найдены → логирование HTML snippet
- Сетевые ошибки → логирование

#### Функция: `handle_tik_tok_link(message: Message)`
**Назначение:** Обработка TikTok ссылок от пользователя
**Логика:**
1. Вызов `get_tiktok_download_link(message.text)`
2. Создание `InputFile.from_url(download_link)`
3. Отправка видео с кнопкой "Распознать песню"

---

## Конфигурация

### 8. Конфиг: `config/config.py`
**Основные настройки:**
- `TELEGRAM_TOKEN` - токен Telegram бота
- `VK_TOKENS` - список токенов VK Audio API (из `vk_tokens.txt`)
- `RUCAPTCHA_TOKEN` - токен для решения капчи
- `SONGS_PER_PAGE` - количество песен на странице
- `MAX_SONG_PAGES_COUNT` - максимум страниц результатов

---

## База данных

### 9. Модели: `src/database/`

#### `songs_hashes.py`
**Функция:** `get_song_file_id(song_id: int, owner_id: int) -> str | None`
- Получение `file_id` из БД для кэширования

**Функция:** `save_song_if_not_hashed(song_id: int, owner_id: int, file_id: str)`
- Сохранение `file_id` в БД

#### `users.py`
**Функция:** `update_user_lang_code(telegram_id: int, new_lang_code: str)`
- Обновление языка пользователя

---

## Логирование

### 10. Логгер: `src/utils/logging.py`

#### Функция: `setup_logger()`
**Назначение:** Настройка loguru
**Параметры:**
- Файл: `logs/logs.log`
- Ротация: ежедневно в 10:00
- Сжатие: ZIP

**Уровни логирования в проекте:**
- `INFO` - основные события (запросы, результаты)
- `DEBUG` - детальная информация (ответы API)
- `WARNING` - предупреждения (пустые результаты)
- `ERROR` - ошибки (недоступные сервисы)
- `EXCEPTION` - критические ошибки с трейсбеком

---

## Workflow выполнения запроса

### Пример: Пользователь ищет "Imagine Dragons"

```
1. message.text = "Imagine Dragons"
   └─> handle_text_message()

2. SessionsManager().get_available_service()
   ├─> Проверка services: {'VK_0': Session, 'VK_1': Session}
   ├─> Проверка кэша: {VK_0: 1/3}
   └─> Возврат: VK_1 (свежая сессия)

3. service.search_songs_by_text("Imagine Dragons", count=8)
   ├─> __search() с параметрами {q: "Imagine Dragons", sort: 2}
   ├─> __get_response_content("search", params)
   │   ├─> POST https://api.vk.com/method/audio.search
   │   └─> Если капча: captcha_decoder.get_captcha_key() → повтор
   └─> Возврат: (234, [Song1, Song2, ...])

4. UserKeyboards.get_found_songs(songs, page=1, max=29)
   └─> InlineKeyboard с SongCallback(id, owner_id)

5. message.answer(text, reply_markup)
   └─> Отправка пользователю

--- Пользователь нажимает на песню ---

6. handle_show_song_callback(callback, SongCallback)
   ├─> songs_hashes.get_song_file_id(123, 456)
   ├─> Если None:
   │   ├─> service.get_song(456, 123)
   │   └─> InputFile.from_url(song.url)
   ├─> send_audio_message(file)
   └─> songs_hashes.save_song_if_not_hashed(file_id)
```

---

## Ключевые особенности архитектуры

### 1. Пул VK сессий
- **Цель:** Распределение нагрузки между токенами
- **Механизм:** TTL кэш (1.5 сек) + счетчик использования (макс. 3)
- **Отказоустойчивость:** Автоматическое переключение на свободные токены

### 2. Кэширование file_id
- **Цель:** Избежать повторной загрузки файлов
- **Ключ:** `{song_id}_{owner_id}`
- **Эффект:** Мгновенная отправка при повторном запросе

### 3. Обработка капчи
- **Сервис:** RuCaptcha
- **Процесс:** Автоматическое решение → повторный запрос
- **Прозрачность:** Пользователь не видит задержек

### 4. Логирование на каждом шаге
- **Префиксы:** 🔍 (поиск), 📊 (результаты), ✅ (успех), ❌ (ошибка)
- **Детализация:** ID пользователя, запрос, количество результатов
- **Дебаг:** Полные ответы API (первые 200 символов)

---

## Диагностика проблем

### Музыка не отображается:

**Шаг 1:** Проверить логи запуска
```
✅ Активных VK сессий: 2  <- должно быть > 0
```

**Шаг 2:** Проверить логи поиска
```
🔍 [ШАГ 4] Начинаю поиск в VK: 'запрос'
📊 [ШАГ 5] Результат поиска: найдено 234 песен
```

**Шаг 3:** Проверить VK токены
```bash
python check_vk_tokens.py
```

**Шаг 4:** Проверить доступность VK API
- Firewall блокирует api.vk.com?
- Прокси настроен?

### Кнопки не работают:

**Причина 1:** Нет подписки на канал
- Фильтр `IsSubscriberFilter` блокирует callback

**Причина 2:** Устаревшие данные callback
- Перезапустить бота: `python main.py`

---

## Зависимости

```
aiogram - Telegram Bot API
aiohttp - Асинхронные HTTP запросы
loguru - Логирование
playwright - Браузерная автоматизация (для TikTok)
beautifulsoup4 - Парсинг HTML
```

---

## Переменные окружения (.env)

```
TELEGRAM_TOKEN=ваш_токен_бота
RUCAPTCHA_TOKEN=токен_рукапчи
DATABASE_URL=путь_к_базе_данных
```

---

Этот документ описывает полную структуру проекта для понимания AI агентом логики работы системы.
