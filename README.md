# 🤖 Telegram AI Bot

Production-ready Telegram-бот с поддержкой контекстного AI-чата.

**Стек:** Python 3.12 · aiogram 3 · OpenAI GPT-4o mini · PostgreSQL 16 · Redis 7 · SQLAlchemy (async) · Alembic · Docker

---

## ✨ Возможности

- 💬 Контекстный AI-чат (GPT-4o mini) с памятью последних 20 сообщений
- 🔄 Сброс контекста одной кнопкой
- 📊 Личная статистика (запросы, токены, сообщения)
- 🛡️ Антифлуд middleware
- 🗄️ Полная история чатов в PostgreSQL
- ⚡ Redis FSM-хранилище для multi-instance деплоя
- 🐳 Полный Docker Compose (bot + postgres + redis)
- 📦 Alembic-миграции

---

## 🚀 Быстрый старт (Docker — рекомендуется)

### 1. Клонируйте репозиторий
```bash
git clone https://github.com/yourname/tg_ai_bot.git
cd tg_ai_bot
```

### 2. Создайте `.env`
```bash
cp .env.example .env
```
Откройте `.env` и заполните обязательные поля:

| Переменная | Где получить |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) → /newbot |
| `OPENAI_API_KEY` | [platform.openai.com](https://platform.openai.com/api-keys) |
| `DATABASE_URL` | Уже настроен для docker-compose |
| `REDIS_URL` | Уже настроен для docker-compose |

### 3. Запустите
```bash
docker compose up --build -d
```
Бот автоматически выполнит миграции и начнёт работу.

### 4. Логи
```bash
docker compose logs -f bot
```

### 5. Остановка
```bash
docker compose down
# Удалить данные БД:
docker compose down -v
```

---

## 🛠 Локальная разработка

### Предварительные требования
- Python 3.12+
- PostgreSQL 14+
- Redis 6+ (опционально)

### Установка
```bash
# Виртуальное окружение
python -m venv .venv
source .venv/bin/activate       # Linux/macOS
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt
cp .env.example .env
# Отредактируйте .env: DATABASE_URL укажите на локальный Postgres
```

### Миграции
```bash
# Применить все миграции
alembic upgrade head

# Создать новую миграцию (после изменений в models.py)
alembic revision --autogenerate -m "describe change"

# Откатить последнюю
alembic downgrade -1
```

### Запуск
```bash
python bot.py
```

---

## 📐 Архитектура

```
bot.py                      ← точка входа, polling, DI настройка
app/
├── config.py               ← все настройки (pydantic-settings + .env)
├── states.py               ← FSM состояния
├── db/
│   ├── engine.py           ← async engine + session factory
│   ├── models.py           ← ORM: User, ConversationSession, Message
│   └── repository.py       ← весь SQL (Data Access Layer)
├── handlers/
│   ├── start.py            ← /start, /help
│   ├── chat.py             ← основной AI-чат
│   ├── menu.py             ← кнопки меню + inline callbacks
│   └── errors.py           ← глобальный обработчик ошибок
├── keyboards/
│   └── main_kb.py          ← все клавиатуры (единый источник)
├── middlewares/
│   ├── db.py               ← AsyncSession → handler data["db"]
│   └── throttling.py       ← антифлуд (TTLCache)
├── services/
│   ├── openai_service.py   ← обёртка над openai async client
│   └── user_service.py     ← оркестрация pipeline запроса
└── utils/
    └── logger.py           ← настройка logging
migrations/
├── env.py                  ← async alembic env
└── versions/001_*.py       ← начальная схема
```

### Поток обработки сообщения

```
Telegram → aiogram → ThrottlingMiddleware
                   → DbSessionMiddleware (создаёт AsyncSession)
                   → FSM check (ChatStates.idle)
                   → chat.handle_message()
                        → user_service.handle_user_message()
                             → repository.get_or_create_user()
                             → repository.get_or_create_active_session()
                             → repository.get_session_messages()
                             → openai_service.generate_ai_response()
                             → repository.add_message() × 2
                             → repository.increment_user_requests()
                        ← (reply, tokens)
                   → message.answer(reply)
```

---

## 🗄️ Схема базы данных

```sql
users
  id            BIGINT PK        -- Telegram user ID
  username      VARCHAR(64)
  first_name    VARCHAR(256)
  last_name     VARCHAR(256)
  language_code VARCHAR(8)
  is_active     BOOLEAN
  is_banned     BOOLEAN
  total_requests INT
  created_at    TIMESTAMPTZ
  updated_at    TIMESTAMPTZ

conversation_sessions
  id         SERIAL PK
  user_id    BIGINT FK → users.id
  is_active  BOOLEAN
  created_at TIMESTAMPTZ
  closed_at  TIMESTAMPTZ

messages
  id          SERIAL PK
  user_id     BIGINT FK → users.id
  session_id  INT    FK → conversation_sessions.id
  role        ENUM(user, assistant, system)
  content     TEXT
  tokens_used INT
  created_at  TIMESTAMPTZ
```

---

## ⚙️ Переменные окружения

| Переменная | По умолчанию | Описание |
|---|---|---|
| `BOT_TOKEN` | **обязательна** | Telegram Bot API токен |
| `OPENAI_API_KEY` | **обязательна** | OpenAI API ключ |
| `DATABASE_URL` | **обязательна** | PostgreSQL DSN |
| `REDIS_URL` | `None` | Redis DSN (FSM storage) |
| `OPENAI_MODEL` | `gpt-4o-mini` | Модель OpenAI |
| `OPENAI_MAX_TOKENS` | `1024` | Макс. токенов в ответе |
| `OPENAI_TEMPERATURE` | `0.7` | Температура генерации |
| `OPENAI_SYSTEM_PROMPT` | *встроен* | Системный промпт |
| `LOG_LEVEL` | `INFO` | Уровень логирования |
| `THROTTLE_RATE_LIMIT` | `0.5` | Антифлуд (сек/сообщение) |
| `MAX_HISTORY_MESSAGES` | `20` | Глубина контекста |

---

## 🔧 Полезные команды

```bash
# Посмотреть текущую ревизию БД
alembic current

# История миграций
alembic history --verbose

# Пересоздать контейнеры без потери данных
docker compose up --build --force-recreate bot

# Подключиться к Postgres
docker compose exec db psql -U bot_user -d bot_db

# Мониторинг Redis
docker compose exec redis redis-cli monitor
```

---

## 📝 Лицензия

MIT
