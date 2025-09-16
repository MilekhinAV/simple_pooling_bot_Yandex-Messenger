# Yandex Messenger Echo Bot

Этот проект представляет собой простого **бота для Яндекс.Мессенджера**, который получает новые сообщения через API и отвечает пользователю, повторяя его текст.

## Структура проекта

* `bot.py` — основной код бота:

  * подключение к API Яндекс.Мессенджера,
  * получение новых сообщений (`getUpdates`),
  * обработка входящих обновлений,
  * отправка ответа пользователю (`sendText`).
* `requirements.txt` — список зависимостей Python.

## Установка

1. Клонировать проект:

   ```bash
   git clone <repo_url>
   cd <repo_folder>
   ```

2. Создать виртуальное окружение и активировать его:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Установить зависимости:

   ```bash
   pip install -r requirements.txt
   ```

## Переменные окружения

Необходимо указать токен бота, выданный Яндекс.Мессенджером.
Экспортируй его в переменную окружения:

```bash
export YABOT_TOKEN="y0_xxxxx"
```

## Запуск бота

```bash
python bot.py
```

После запуска бот будет:

* периодически опрашивать API Яндекс.Мессенджера (`getUpdates`),
* выводить входящие сообщения в консоль,
* отправлять ответ пользователю в формате:

```
Вы написали: <оригинальный текст>
```

## Отладка

* В коде предусмотрены сообщения `[DEBUG]` и `[ERROR]` для упрощения диагностики.
* Если API возвращает ошибку или невалидный JSON, полный ответ будет выведен в консоль.

## Зависимости

Указаны в `requirements.txt`:

* `requests` — для работы с API,
* `numpy` — (зарезервировано для возможной аналитики или обработки данных, сейчас в коде не используется).

---

# Инструкция для Docker


## Шаг-за-шагом (Docker + Compose)

### 1) `Dockerfile`

Создайте файл `Dockerfile` в корне проекта рядом с `bot.py` и `requirements.txt`:

```dockerfile
# 1. Базовый образ (легкий и безопасный)
FROM python:3.12-slim

# 2. Переменные окружения для корректной работы Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Установка системных зависимостей (по минимуму)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl tzdata \
 && rm -rf /var/lib/apt/lists/*

# 4. Рабочая директория в контейнере
WORKDIR /app

# 5. Копируем только зависимости для кеширования слоев
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 6. Копируем исходники
COPY bot.py /app/bot.py

# 7. Непривилегированный пользователь
RUN useradd -m bot && chown -R bot:bot /app
USER bot

# 8. Переменные окружения (могут быть переопределены в Compose/при запуске)
ENV TZ="Europe/Amsterdam"

# 9. Команда запуска
CMD ["python", "bot.py"]
```

### 2) `.dockerignore`

Чтобы образ был компактнее и сборка — быстрее:

```gitignore
# Общие директории и файлы окружений/IDE
venv/
__pycache__/
*.pyc
*.pyo
*.pyd
*.log

# VCS
.git
.gitignore

# ОС и прочее
.DS_Store
```

### 3) Пример переменных окружения — `.env.example`

Создайте `.env.example` и **скопируйте** его в `.env`, затем заполните токен:

```env
# Токен бота Яндекс.Мессенджера
YABOT_TOKEN=y0_example_token_from_yandex_messenger_api

# Часовой пояс контейнера (по умолчанию Europe/Amsterdam)
TZ=Europe/Amsterdam
```

> В проде используйте секреты (Docker/Swarm/Kubernetes) либо переменные окружения CI/CD. Файл `.env` в репозиторий не коммитится.

### 4) `docker-compose.yml`

Создайте `docker-compose.yml` в корне:

```yaml
version: "3.9"

services:
  yandex-messenger-bot:
    build:
      context: .
      dockerfile: Dockerfile
    image: yandex-messenger-echo-bot:latest
    container_name: yandex-messenger-bot
    restart: unless-stopped
    env_file:
      - .env
    environment:
      # Можно продублировать или переопределить из .env
      - YABOT_TOKEN=${YABOT_TOKEN}
      - TZ=${TZ:-Europe/Amsterdam}
    healthcheck:
      test: ["CMD-SHELL", "python -c 'import sys; import requests as r; sys.exit(0 if r else 1)'"]
      interval: 30s
      timeout: 5s
      retries: 3
    # сети/прокси не требуются, т.к. бот инициирует исходящие запросы к API
```

### 5) Сборка образа

```bash
docker compose build
```

### 6) Запуск

```bash
docker compose up -d
```

Проверить логи:

```bash
docker compose logs -f
```

Остановить:

```bash
docker compose down
```

Пересобрать после изменений:

```bash
docker compose build --no-cache && docker compose up -d
```

---

## Проверка работоспособности

1. Убедитесь, что в `.env` указан валидный токен: `YABOT_TOKEN=y0_...`.
2. После запуска в логах должны появляться опросы API. При входящем сообщении бот отвечает текстом вида:

   ```
   Вы написали: <оригинальный текст>
   ```
3. Если видите сообщения `[ERROR]` или `[DEBUG]` — это встроенные подсказки из `bot.py` (например, отсутствие ключа `updates` или не-OK HTTP-статус). Они помогут быстро локализовать проблему.

---

## Советы для продакшена

* **Переменные и секреты**: передавайте `YABOT_TOKEN` только через переменные окружения/секреты CI/CD (не храните токен в коде).
* **Рестарт-политика**: `restart: unless-stopped` уже задан — контейнер перезапустится при сбое.
* **Наблюдаемость**: заверните логи контейнера в ваш централизованный сборщик (Loki/ELK/Datadog и т.д.).
* **Сетевые ограничения**: убедитесь, что исходящие соединения к `https://botapi.messenger.yandex.net` разрешены (проксирование, egress-политики).
* **Таймауты**: в `bot.py` уже выставлены таймауты HTTP-запросов (15s) и пауза между опросами (1s). Регулируйте при необходимости.

---

## Быстрый старт без Compose (чистый Docker)

```bash
# 1) Сборка
docker build -t yandex-messenger-echo-bot:latest .

# 2) Запуск
docker run -d --name yandex-messenger-bot \
  -e YABOT_TOKEN="y0_example_token_from_yandex_messenger_api" \
  -e TZ="Europe/Amsterdam" \
  --restart unless-stopped \
  yandex-messenger-echo-bot:latest

# 3) Логи
docker logs -f yandex-messenger-bot
```


