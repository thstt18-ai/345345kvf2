
# syntax=docker/dockerfile:1.4

# ==========================================
# Stage 1: Builder - установка зависимостей
# ==========================================
FROM python:3.11-slim as builder

WORKDIR /app

# Системные зависимости для компиляции
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Копируем requirements и устанавливаем зависимости
COPY requirements.txt ./
RUN pip install --no-cache-dir --user -r requirements.txt

# ==========================================
# Stage 2: Runtime - финальный образ
# ==========================================
FROM python:3.11-slim

# Создаем пользователя для безопасности
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# Системные зависимости для Playwright и ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium \
    chromium-driver \
    ffmpeg \
    libglib2.0-0 \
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
    libcairo2 \
    fonts-liberation \
    curl \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Копируем установленные Python пакеты из builder
COPY --from=builder /root/.local /home/appuser/.local

# Настраиваем PATH для пользовательских пакетов
ENV PATH=/home/appuser/.local/bin:$PATH
ENV PYTHONPATH=/app:$PYTHONPATH
ENV PYTHONUNBUFFERED=1

# Настройки Playwright
ENV PLAYWRIGHT_BROWSERS_PATH=/home/appuser/.cache/ms-playwright
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=0

# Копируем проект
COPY --chown=appuser:appuser . .

# Переключаемся на пользователя
USER appuser

# Устанавливаем Playwright браузеры
RUN python -m playwright install chromium --with-deps || true

# Создаем необходимые директории
RUN mkdir -p logs db_exports data

# Проверяем наличие конфигурации
RUN python -c "from config.config import Config; print('✅ Config loaded successfully')" || echo "❌ Config load failed"

# Точка входа
CMD ["python", "main.py"]
