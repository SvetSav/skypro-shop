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
| Web-фреймворк | FastAPI 0.115+ |
| ORM | SQLAlchemy 2.0 (async) |
| БД | PostgreSQL 16 |
| Драйвер БД | asyncpg 0.31+ |
| Миграции | Alembic (async template) |
| Конфиг | pydantic-settings 2.6+ |
| JWT | PyJWT 2.15+ (HS256) |
| Хеширование паролей | pwdlib + bcrypt |
| Тесты | pytest + pytest-asyncio + httpx (AsyncClient) |
| Линтер | ruff (замена black + isort + flake8) |
| Контейнеризация | Docker + docker-compose |
| CI | GitHub Actions (будет добавлен на финальном этапе) |

## Структура проекта
```
skypro-shop/
├── app/
│   ├── api/
│   │   ├── deps.py                     
│   │   └── v1/
│   │       ├── api.py                 
│   │       └── endpoints/
│   │           ├── auth.py              
│   │           └── health.py            
│   ├── core/
│   │   ├── config.py                    
│   │   ├── security.py                  
│   │   └── exceptions.py               
│   ├── db/
│   │   ├── base.py                      
│   │   └── session.py                   
│   ├── models/
│   │   ├── __init__.py                  
│   │   ├── user.py                      
│   │   ├── product.py                   
│   │   └── refresh_token.py            
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py                      
│   │   ├── product.py                   
│   │   └── auth.py                      
│   ├── services/
│   │   └── auth_service.py              
│   ├── tests/
│   │   ├── conftest.py                 
│   │   └── test_auth.py                 
│   └── main.py                          
├── migrations/
│   ├── versions/
│   │   ├── <hash>_init.py                                 
│   │   ├── <hash>_add_user_and_product_tables.py         
│   │   └── <hash>_add_refresh_tokens_table.py             
│   ├── env.py                           
│   ├── script.py.mako                  
│   └── README                        
├── .env.example                  
├── .gitignore                          
├── alembic.ini                       
├── docker-compose.yml              
├── Dockerfile                    
├── pyproject.toml                      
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

Порог покрытия — 75% (требование ТЗ). На финальном этапе в CI будет `--cov-fail-under=75` — сборка упадёт, если покрытие ниже.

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
☑ Этап 0: подготовка окружения, Git, ruff\
☑ Этап 1: скелет проекта + Docker\
☑ Этап 2: конфиг + async БД (SQLAlchemy + Alembic)\
☑ Этап 3: модели User/Product + валидаторы\
☑ Этап 4: регистрация и авторизация (JWT + opaque refresh)\
☑ Этап 5: Product CRUD + CLI create-admin\
☑ Этап 6: корзина\
☑ Этап 7: CI + README (расширенный) + coverage badge\
□ Этап 8: финальный релиз v1.0.0

## Лицензия
Учебный проект. Свободное использование в образовательных целях.