# Skypro Shop API

[![CI](https://github.com/SvetSav/skypro-shop/actions/workflows/ci.yml/badge.svg)](https://github.com/SvetSav/skypro-shop/actions/workflows/ci.yml)
[![Coverage](https://raw.githubusercontent.com/SvetSav/skypro-shop/python-coverage-comment-action-data/badge.svg)](https://github.com/SvetSav/skypro-shop/tree/python-coverage-comment-action-data)

API backend для сервиса покупки товаров для авторизованных пользователей.

## О проекте

Сервис позволяет:
- Регистрироваться и авторизовываться (JWT + opaque refresh-token).
- Просматривать список активных товаров (для авторизованных пользователей).
- Управлять товарами (только для администратора): добавление, редактирование, soft delete.
- Управлять корзиной: добавление/удаление товаров, очистка, подсчёт общей стоимости.

## Технологический стек

| Слой | Технология |
|---|---|
| Язык | Python 3.14 |
| Web-фреймворк | FastAPI 0.163+ |
| ORM | SQLAlchemy 2.0 (async) |
| БД | PostgreSQL 16 |
| Драйвер БД | asyncpg 0.31+ |
| Миграции | Alembic (async template) |
| Конфиг | pydantic-settings 2.16+ |
| JWT | PyJWT 2.15+ (HS256) |
| Хеширование паролей | pwdlib 0.4+ + bcrypt |
| Тесты | pytest 8.4+ + pytest-asyncio 1.4+ + httpx (AsyncClient) + pytest-cov |
| Линтер | ruff (замена black + isort + flake8) |
| Контейнеризация | Docker + docker-compose |
| CI | GitHub Actions (Postgres 16, Python 3.14, ruff, pytest, coverage badge) |

## Структура проекта

```
skypro-shop/
├── .github/
│   └── workflows/
│       └── ci.yml                       # CI: Postgres 16, Python 3.14, ruff, pytest, coverage badge
├── app/
│   ├── api/
│   │   ├── deps.py                      # get_current_user, require_admin
│   │   └── v1/
│   │       ├── api.py                   # Главный роутер API v1
│   │       └── endpoints/
│   │           ├── auth.py              # /auth/* (register, login, refresh, logout, me)
│   │           ├── products.py          # /products/* (CRUD, admin-only для POST/PATCH/DELETE)
│   │           ├── cart.py              # /cart/* (get, add items, remove item, clear, total)
│   │           └── health.py            # /health
│   ├── cli.py                           # CLI create-admin (доверенный канал bootstrap)
│   ├── core/
│   │   ├── config.py                    # Settings (pydantic-settings, чтение .env)
│   │   ├── security.py                  # JWT, bcrypt, opaque refresh-token
│   │   └── exceptions.py                # Кастомный handler для 401
│   ├── db/
│   │   ├── base.py                      # DeclarativeBase
│   │   └── session.py                   # async engine, async_sessionmaker, get_db
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                      # User
│   │   ├── product.py                   # Product
│   │   ├── refresh_token.py             # RefreshToken (opaque, SHA-256 хеш)
│   │   └── cart.py                      # Cart (OneToOne к User), CartItem (UNIQUE cart_id+product_id)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py                      # UserCreate (валидаторы password/phone/confirm_password), UserRead
│   │   ├── product.py                   # ProductCreate, ProductUpdate, ProductRead
│   │   ├── auth.py                      # LoginRequest, TokenResponse, RefreshRequest, LogoutRequest
│   │   └── cart.py                      # CartItemAdd, AddItemsRequest, CartRead, CartTotal
│   ├── services/
│   │   ├── auth_service.py              # register, authenticate, refresh rotation, create_admin_user
│   │   ├── product_service.py           # list_active, create, update, soft_delete
│   │   └── cart_service.py              # lazy cart, batch add (ON CONFLICT), remove, clear, total
│   ├── tests/
│   │   ├── conftest.py                  # session fixtures, admin_client, user_client, clean_tables
│   │   ├── test_auth.py                 # 21 тест
│   │   ├── test_products.py             # 13 тестов
│   │   ├── test_cart.py                 # 17 тестов
│   │   └── test_cli.py                  # 2 теста (create_admin_user)
│   └── main.py                          # FastAPI app, /health, exception handler
├── migrations/
│   ├── versions/
│   │   ├── <hash>_init.py                                     # пустая точка отсчёта
│   │   ├── <hash>_add_user_and_product_tables.py              # users, products
│   │   ├── <hash>_add_refresh_tokens_table.py                 # refresh_tokens
│   │   └── <hash>_add_cart_and_cart_items_tables.py           # carts, cart_items
│   ├── env.py                           # async Alembic, target_metadata = Base.metadata
│   ├── script.py.mako
│   └── README
├── .env.example                         # шаблон (не содержит секретов)
├── .gitignore
├── alembic.ini
├── docker-compose.yml                   # app + postgres:16, healthcheck, порт 5433
├── Dockerfile                           # python:3.14-slim, uvicorn
├── pyproject.toml                       # ruff (E,W,F,I) + pytest + coverage
├── requirements.txt
└── README.md
```

## Требования

- **Python 3.14** (проверено на 3.14.0)
- **Docker Desktop** (Windows/macOS/Linux) — для запуска контейнеров `app` и `db`
- **Git** — для клонирования репозитория

## Установка и запуск

### 1. Клонировать репозиторий

```
git clone https://github.com/SvetSav/skypro-shop.git
cd skypro-shop
```

### 2. Создать локальный .env из шаблона

```
Copy-Item .env.example .env
```

Откройте .env и задайте значения:

SECRET_KEY — сгенерируйте через python -c "import secrets; print(secrets.token_hex(32))"

Остальное можно оставить по умолчанию для локальной разработки.

### 3. Запустить контейнеры

```
docker compose up --build -d
```

Что произойдёт:

Соберётся образ приложения (python:3.14-slim + зависимости).

Запустится контейнер skypro_db (PostgreSQL 16) с healthcheck.

Запустится контейнер skypro_app (uvicorn на порту 8000).

⚠️ Если на вашей машине уже установлен локальный PostgreSQL на порту 5432 — он конфликтует с Docker.
В docker-compose.yml для сервиса db используется проброс 5433:5432 (внешний порт 5433 → внутренний 5432).
Если у вас свободен 5432 — можно вернуть 5432:5432.

### 4. Применить миграции

```
docker compose exec app alembic upgrade head
```

Ожидается:

```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade ... -> ..., add refresh_tokens table
```

### 5. Проверить работоспособность

```
curl http://localhost:8000/health
# {"status":"ok"}
```

Swagger-документация: http://localhost:8000/docs

### 6. Создание первого администратора (CLI)

Публичного эндпоинта смены роли **нет** — это осознанное решение: публичный
эндпоинт повышения в роли — вектор эскалации привилегий (любой пользователь
мог бы повысить себя до админа). Первый админ создаётся через CLI — доверенный
внеполосный канал.

```
docker compose exec app python -m app.cli create-admin \
    --email admin@example.com \
    --password 'StrongPass1!' \
    --phone '+71234567890' \
    [--full-name 'Administrator']
```

**Ожидаемый вывод:**
```
Admin created: id=1, email=admin@example.com, phone=+71234567890, is_admin=True
```

После этого можно логиниться под этим email/паролем и работать с
админскими эндпоинтами (`POST/PATCH/DELETE /api/v1/products`).

## Запуск тестов
Тесты запускаются **внутри Docker-контейнера** — это гарантирует, 
что тестовая среда идентична production (Linux + `asyncpg`).

### Один раз: создать тестовую БД

```
docker compose exec db psql -U skypro_user -d skypro_db -c "CREATE DATABASE skypro_test_db;"
```

### Запустить тесты

```
docker compose exec app pytest -v
```

**Ожидается:** все тесты `PASSED`.

### Покрытие

```
docker compose exec app pytest --cov=app --cov-report=term-missing
```

Порог покрытия — 75% (требование ТЗ). В CI используется `--cov-fail-under=75` — сборка упадёт, если покрытие ниже. 
Текущее покрытие — ~87%.

### Почему не `pytest` на хосте

`asyncpg 0.31` на Python 3.14 + Windows нестабилен на уровне TCP (`ConnectionResetError` из-за конфликта 
`ProactorEventLoop` и socket-стека). В Docker-контейнере (Linux) такой проблемы нет.
Production работает на `asyncpg` (Linux) — поэтому тесты в Docker запускают **тот же драйвер**, 
что и production.

## Линтер

```
ruff check .        # проверка
ruff format .       # форматирование (замена black)
ruff check --fix .  # автоисправления
```

Конфигурация — в pyproject.toml. Правила: pycodestyle (E, W), Pyflakes (F), isort (I).

## API-эндпоинты
| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | Публичный | Проверка работоспособности |
| POST | `/api/v1/auth/register` | Публичный | Регистрация |
| POST | `/api/v1/auth/login` | Публичный | Логин (email или phone + password) |
| POST | `/api/v1/auth/refresh` | Публичный | Ротация refresh-token |
| POST | `/api/v1/auth/logout` | Публичный | Отзыв refresh-token |
| GET | `/api/v1/auth/me` | Авторизованный | Профиль текущего пользователя |
| GET | `/api/v1/products` | Авторизованный | Список активных товаров |
| POST | `/api/v1/products` | Админ | Создать товар |
| PATCH | `/api/v1/products/{id}` | Админ | Частичное обновление |
| DELETE | `/api/v1/products/{id}` | Админ | Soft delete (`is_active=False`) |
| GET | `/api/v1/cart` | Авторизованный | Корзина пользователя (404, если пусто) |
| POST | `/api/v1/cart/items` | Авторизованный | Batch-добавление товаров |
| DELETE | `/api/v1/cart/items/{id}` | Авторизованный | Удалить позицию |
| DELETE | `/api/v1/cart` | Авторизованный | Полная очистка (204) |
| GET | `/api/v1/cart/total` | Авторизованный | Сумма (только active-товары) |

## Swagger UI

Интерактивная документация API доступна по адресу:

- **Локально:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

Swagger генерируется автоматически из Pydantic-схем и типов FastAPI. В интерфейсе можно:
- Посмотреть все эндпоинты с параметрами и схемами ответов.
- Авторизоваться (кнопка **Authorize** → вставить access_token).
- Выполнить запрос («Try it out» → **Execute**) без `curl`.

Пример для скриншота: `POST /api/v1/auth/register` → успешный ответ 201.

## Примеры запросов (curl)

Регистрация
```
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Test User","email":"test@example.com","phone":"+71234567890","password":"StrongPass1!","confirm_password":"StrongPass1!"}'
```
Windows PowerShell: используйте curl.exe (с расширением) вместо curl — в PowerShell curl это алиас Invoke-WebRequest, 
не поддерживающий флаги -X, -H, -d.

Логин
```
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"login":"test@example.com","password":"StrongPass1!"}'
  ```
Проверка 401 с точным телом (требование ТЗ)
```
curl http://localhost:8000/api/v1/auth/me
# {"code":401,"message":"Unauthorized"}
```

Products

**Все эндпоинты требуют `Authorization: Bearer <access_token>`.**

Список активных товаров (любой авторизованный пользователь)
```
curl http://localhost:8000/api/v1/products \
  -H "Authorization: Bearer $TOKEN"
```

Создать товар (только администратор, иначе 403)
```
curl -X POST http://localhost:8000/api/v1/products \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Товар","price":1000}'
```

Обновить товар (только администратор)
```
curl -X PATCH http://localhost:8000/api/v1/products/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"price":1500}'
```

Soft delete — товар скрывается из выдачи, но остаётся в БД (только администратор)
```
curl -X DELETE http://localhost:8000/api/v1/products/1 \
  -H "Authorization: Bearer $TOKEN"
```

Cart

Добавить 2 товара (batch). Атомарно: если хоть один невалиден — 404.
```
curl -X POST http://localhost:8000/api/v1/cart/items \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"items":[{"product_id":1,"quantity":2},{"product_id":2,"quantity":1}]}'
```

Корзина целиком
```
curl http://localhost:8000/api/v1/cart -H "Authorization: Bearer $TOKEN"
```

Сумма (неактивные товары игнорируются)
```
curl http://localhost:8000/api/v1/cart/total -H "Authorization: Bearer $TOKEN"
# {"total": 500}
```

Удалить позицию
```
curl -X DELETE http://localhost:8000/api/v1/cart/items/1 \
  -H "Authorization: Bearer $TOKEN"
```

Очистить корзину
```
curl -X DELETE http://localhost:8000/api/v1/cart \
  -H "Authorization: Bearer $TOKEN"
```

**Поведение:**
- Повторное добавление того же товара **увеличивает quantity** (не отклоняется, не дублирует строку) —
`UNIQUE(cart_id, product_id)` + `ON CONFLICT DO UPDATE`.
- Если товар стал `is_active=False` после добавления — он **остаётся** в корзине (не ломаем историю),
но **не учитывается** в `GET /cart/total`.
- Корзина создаётся **лениво**: пока пользователь ничего не добавил, `GET /cart` вернёт 404.

## Известные ограничения и принятые решения
### Трактовка ТЗ по паролю
ТЗ требует: «≥8 символов, только латиница, ≥1 uppercase, ≥1 спецсимвол $%&!:».

Трактовка: «только латиница» = запрет кириллицы; цифры разрешены; спецсимволы — строго из набора $%&!:. 
Сверх ТЗ добавлены требования lowercase и digit — стандартная практика безопасности.

Если трактовка не верна — это одна строка в app/schemas/user.py::validate_password: удалить (?=.*[a-z]) и (?=.*\d) 
из регулярного выражения.

### Refresh-token — opaque, не JWT
JWT-refresh нельзя отозвать без чёрного списка. Opaque-token (случайная строка) с записью в БД решает это: 
при /refresh — ротация, при /logout — revoked=True. В БД хранится только SHA-256-хеш токена (не сам токен),
поэтому утечка БД не даёт восстановить рабочие refresh-токены.

### Пароли — bcrypt, не sha256
Пароль — низкая энтропия, нужен медленный bcrypt (защита от брутфорса).
Refresh — 256 бит энтропии, можно быстрый sha256 (детерминированный, индексируемый).

### 401 — точное тело
Все защищённые эндпоинты возвращают ровно {"code": 401, "message": "Unauthorized"} с HTTP-статусом 401.
Реализовано глобальным exception handler'ом (app/core/exceptions.py), а не стандартным HTTPException(detail=...).
Покрыто тестом на точное совпадение.

## Статус проекта
[x] Этап 0: подготовка окружения, Git, ruff
[x] Этап 1: скелет проекта + Docker
[x] Этап 2: конфиг + async БД (SQLAlchemy + Alembic)
[x] Этап 3: модели User/Product + валидаторы
[x] Этап 4: регистрация и авторизация (JWT + opaque refresh)
[x] Этап 5: Product CRUD + CLI create-admin
[x] Этап 6: корзина
[x] Этап 7: CI + README (расширенный) + coverage badge
[x] Этап 8: финальный релиз v1.0.0

**Проект готов к защите. Версия 1.0.0.**

## Соответствие ТЗ

Таблица строго соответствует пунктам из Технического Задания.

### Задача

| Пункт ТЗ | Реализация (файл) | Тест |
|---|---|---|
| **Регистрация: ФИО, email (уникальный), телефон (уникальный), пароль и подтверждение. Все поля обязательны.** | `app/schemas/user.py::UserCreate`, `app/api/v1/endpoints/auth.py::register` | `test_register_success`, `test_register_passwords_mismatch` |
| **Пароль: не менее 8 символов, только латиница, минимум 1 символ верхнего регистра, минимум 1 спецсимвол ($%&!:).** | `app/schemas/user.py::validate_password` (regex) | `test_register_weak_password` (6 кейсов) |
| **Телефон должен начинаться с +7 и содержать 10 цифр.** | `app/schemas/user.py::UserCreate.phone` (regex `^\+7\d{10}$`) | `test_register_invalid_phone` |
| **Авторизация с использованием email или телефона и пароля.** | `app/api/v1/endpoints/auth.py::login`, `app/services/auth_service.py::authenticate` | `test_login_by_email_success`, `test_login_by_phone_success` |
| **После авторизации доступ к списку всех активных товаров.** | `app/api/v1/endpoints/products.py::list_products`, `product_service.py::list_active` (фильтр `is_active=True`) | `test_list_products_as_user_returns_only_active` |
| **Таблица товаров: name, price, created_at, updated_at, is_active.** | `app/models/product.py`, миграция `1f0c2b33503a` | — (проверяется через CRUD тесты) |
| **Методы добавления, редактирования и удаления товаров (только админ).** | `app/api/v1/endpoints/products.py`, `app/api/deps.py::require_admin` | `test_create_product_as_admin`, `test_create_product_as_user_forbidden`, `test_update_product_as_user_forbidden` |
| **Объект корзины, содержащий список товаров.** | `app/models/cart.py` (`Cart`, `CartItem`), миграция `9f615ba24667` | — (проверяется через CRUD корзины) |
| **Добавление товаров в корзину (одного или нескольких).** | `app/api/v1/endpoints/cart.py::add_items` (batch), `cart_service.py::add_items` | `test_add_single_item`, `test_add_multiple_items_batch` |
| **Удаление товаров из корзины и полная очистка.** | `app/api/v1/endpoints/cart.py::remove_item`, `clear_cart` | `test_remove_item`, `test_clear_cart`, `test_clear_empty_cart_is_idempotent` |
| **Общая стоимость товаров в корзине.** | `app/api/v1/endpoints/cart.py::get_total`, `cart_service.py::get_total` | `test_total_counts_active_products` |
| **Методы регистрации и авторизации доступны без аутентификации.** | `app/api/v1/endpoints/auth.py` (нет `Depends(get_current_user)`) | — (проверяется тем, что тесты логина проходят без токена) |
| **Методы для работы с товарами и корзиной доступны только авторизованным.** | `app/api/v1/endpoints/products.py`, `cart.py` (все зависят от `get_current_user`) | `test_list_products_unauthorized_exact_401`, `test_get_cart_unauthorized_exact_401` |
| **При неавторизованном доступе возвращать {code: 401, message: "Unauthorized"} с HTTP 401.** | `app/core/exceptions.py::http_exception_handler` | `test_me_without_token_exact_401` (точное совпадение тела) |

### Технические требования

| Пункт ТЗ                                                                 | Реализация (файл) |
|--------------------------------------------------------------------------|---|
| **1. Фреймворк: Использовать FastAPI**                                   | `app/main.py`, `app/api/` |
| **2. База данных: PostgreSQL**                                           | `docker-compose.yml` (`postgres:16`) |
| **3. ORM: SQLAlchemy**                                                   | `app/db/session.py`, `app/models/` |
| **4. Контейнеризация: Docker и Docker-compose**                          | `Dockerfile`, `docker-compose.yml` |
| **5. Аутентификация и авторизация: JWT**                                 | `app/core/security.py` (PyJWT) |
| **6. Пароли: требования безопасности (≥8, латиница, upper, спецсимвол)** | `app/core/security.py::hash_password` (bcrypt), `app/schemas/user.py::validate_password` |
| **7. Телефон: +7 и 10 цифр**                                             | `app/schemas/user.py::UserCreate.phone` |
| **8. Документация: README.md с описанием и инструкциями**                | `README.md` |
| **9. Качество кода: PEP8, код в Git**                                    | `pyproject.toml` (ruff), GitHub репозиторий, CI (`.github/workflows/ci.yml`) |
| **10. Тестирование: покрытие не менее 75%**                              | CI: `pytest --cov-fail-under=75`,  CI: `pytest --cov-fail-under=75`, badge в README (~87%) |
| **11. Асинхронность**                                                    | `asyncpg`, `AsyncSession`, все эндпоинты `async def` |

## Дополнительные архитектурные решения (сверх ТЗ)

Проект реализован с рядом улучшений, выходящих за рамки базового ТЗ, для повышения безопасности и надёжности.

### 1. Refresh-token: Opaque вместо JWT
ТЗ требует только «JWT». Было принято решение использовать JWT для access-токенов (TTL 30 минут), 
а для refresh-токенов — **opaque-строки** (`secrets.token_urlsafe`).
* **Почему:** JWT-refresh нельзя отозвать до истечения срока без ведения чёрного списка. 
* Opaque-токен хранится в БД (в виде SHA-256 хеша) и может быть отозван при `/logout` или скомпрометирован.
* **Файлы:** `app/core/security.py`, `app/models/refresh_token.py`.

### 2. Soft Delete товаров
ТЗ говорит «удаление товаров». Был реализован **soft delete** (`is_active=False`) вместо физического `DELETE`.
* **Почему:** физическое удаление сломало бы внешние ключи (FK) из корзины (`CartItem`). 
* Если пользователь добавил товар, а админ его «удалил», корзина не должна падать с ошибкой.
* **Файлы:** `app/services/product_service.py::soft_delete`.

### 3. Создание первого администратора через CLI
ТЗ требует наличия администратора, но не уточняет, как он появляется. 
Была реализована CLI-команда `python -m app.cli create-admin`.
* **Почему:** публичный эндпоинт повышения прав — это уязвимость (вектор эскалации привилегий). 
* CLI — это безопасный внеполосный канал.
* **Файлы:** `app/cli.py`.

### 4. Защита от Race Condition в корзине
При параллельных запросах на добавление одного товара используется атомарный 
`UPSERT`(`INSERT ... ON CONFLICT DO UPDATE`) и ограничение `UNIQUE(cart_id, product_id)`.
* **Почему:** предотвращает дублирование строк и «lost update» при одновременных запросах.
* **Файлы:** `app/services/cart_service.py::add_items`.

### 5. Трактовка ТЗ по паролю
«Только латиница» трактуется как запрет кириллицы (цифры разрешены). 
Сверх ТЗ добавлены требования к наличию цифры и строчной буквы (стандарт безопасности).
* **Где менять:** если нужно строго по ТЗ, удалить `(?=.*[a-z])` и `(?=.*\d)` из `app/schemas/user.py::validate_password`.

## Лицензия
Учебный проект. Свободное использование в образовательных целях.