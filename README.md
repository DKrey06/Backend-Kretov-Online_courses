# Backend: Онлайн-курсы

Тема №12: **Онлайн-курсы**. Сервис для управления каталогом образовательных курсов, позволяющий добавлять, просматривать и редактировать информацию о занятиях. Предназначен для студентов и преподавателей.

|                          |                                                           |
| ------------------------ | --------------------------------------------------------- |
| Главная сущность         | Курс (Course)                                             |
| Связанная сущность (1:N) | Запись (Enrollment)                                       |
| Фишка                    | JWT + HttpOnly Cookie, защита от CSRF, роли пользователей |
| Стек                     | Python, FastAPI, Pydantic, PostgreSQL, Vue 3 (Vite)       |

## Как запустить

### Бэкенд

```bash
# 1. Клонировать репозиторий
git clone https://github.com/DKrey06/Backend-Kretov-Online_courses.git
cd Backend-Kretov-Online_courses

# 2. Создать и активировать виртуальное окружение
python -m venv venv
.\venv\Scripts\activate

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Применить миграции базы данных
alembic upgrade head

# 5. Запустить сервер
uvicorn main:app --reload

# 6. Заполнить БД тестовыми данными (опционально)
python seed.py
```

Сервис работает на `http://localhost:8000`. Запросы для демонстрации лежат в `requests.http`.

### Фронтенд

```bash
# 1. Перейти в папку с фронтендом
cd frontend

# 2. Установить зависимости
npm install

# 3. Запустить Vite
npm run dev
```

Интерфейс откроется на http://localhost:5173.

## Эндпоинты

| Метод  | Путь                            | Что делает                 | Ответ                               |
| ------ | ------------------------------- | -------------------------- | ----------------------------------- |
| GET    | `/health`                       | Проверка, что сервис жив   | 200 `{"status":"ok"}`               |
| POST   | `/auth/register`                | Регистрация пользователя   | 201; 409 (логин занят); 400         |
| POST   | `/auth/login`                   | Вход и получение JWT       | 200 с access_token; 401; 429        |
| POST   | `/auth/session`                 | Вход через HttpOnly cookie | 200; ставит cookie и CSRF-токен     |
| POST   | `/auth/logout`                  | Выход (удаление cookie)    | 200                                 |
| GET    | `/auth/me`                      | Текущий пользователь       | 200; 401                            |
| POST   | `/api/courses`                  | Создать курс               | 201 и объект с `id`; 400 при ошибке |
| GET    | `/api/courses`                  | Список курсов              | 200                                 |
| GET    | `/api/courses/{id}`             | Получить один курс         | 200; 404                            |
| PATCH  | `/api/courses/{id}`             | Частично изменить          | 200; 400; 404                       |
| PUT    | `/api/courses/{id}`             | Полностью заменить         | 200; 400; 404                       |
| DELETE | `/api/courses/{id}`             | Удалить                    | 204; 404                            |
| POST   | `/api/courses/{id}/enrollments` | Создать запись на курс     | 201 и объект записи; 400/404        |
| GET    | `/api/courses/{id}/enrollments` | Список записей курса       | 200                                 |

## Безопасность

1. Пароли хранятся в виде bcrypt-хеша, в открытом виде нигде не сохраняются.
2. JWT используется для авторизации. Секрет и время жизни токена берутся из .env.
3. Роли (user и admin): админ может редактировать и удалять любые курсы. Через регистрацию стать админом нельзя.
4. Rate Limiting: после 5 неудачных попыток входа за минуту сервер отдаёт 429 Too Many Requests.
5. Cookie + CSRF: реализован безопасный вход через HttpOnly cookie (токен недоступен из JS). Для изменяющих запросов требуется заголовок X-CSRF-Token (защита от CSRF-атак). Запросы с чужих доменов без токена отклоняются с 403.
6. Заголовки безопасности: API и фронтенд отдают X-Content-Type-Options: nosniff и Content-Security-Policy (запрет unsafe-inline для скриптов).
7. XSS: благодаря Vue и textContent, вредоносные скрипты выводятся как обычный текст.

## ER-диаграмма

<!-- С лабы 2. Блок mermaid GitHub рисует сам. -->

```mermaid
erDiagram
    users ||--o{ courses : "владеет"
    courses ||--o{ enrollments : "имеет"

    users {
        int id PK
        varchar username
        varchar hashed_password
        varchar role
    }
    courses {
        int id PK
        varchar title
        varchar teacher
        int seats
        int owner_id FK
    }
    enrollments {
        int id PK
        varchar student
        varchar email
        date enrolled_at
        int course_id FK
    }
```

## Индекс и EXPLAIN

Для ускорения поиска по названию курса создан индекс `ix_courses_title` на колонку `title` (создан через Alembic-миграцию).

Пример запроса и его план выполнения:

```sql
EXPLAIN ANALYZE SELECT * FROM courses WHERE title = 'Backend на FastAPI';
```

Вывод:

```
 Index Scan using ix_courses_title on courses  (cost=0.15..8.17 rows=1 width=32) (actual time=0.023..0.024 rows=0.00 loops=1)
   Index Cond: ((title)::text = 'Backend на FastAPI'::text)
   Index Searches: 1
   Buffers: shared hit=1
 Planning:
   Buffers: shared hit=35
 Planning Time: 2.580 ms
 Execution Time: 0.043 ms
(8 строк)
```

## Интерфейс

![Интерфейс входа](Screenshots/Screen1.png)
![Интерфейс регистрации](Screenshots/Screen2.png)
![Интерфейс страницы курсов](Screenshots/Screen3.png)
