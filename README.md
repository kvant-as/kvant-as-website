# Квант-АС — сайт предприятия

Корпоративный сайт УП «Квант-АС»: витрина услуг (автоматизированные системы
управления, зуботехническая лаборатория, веб-приложения), каталог проектов,
новости и админ-панель для их редактирования. Flask + PostgreSQL, с русской
и английской локализацией.

## Стек технологий

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-Login, Flask-WTF, Flask-Babel, Flask-Bcrypt
- **База данных:** PostgreSQL 17
- **Frontend:** Jinja2-шаблоны, Tailwind CSS (через CDN, без сборки)
- **Локализация:** Flask-Babel / GNU gettext (`.po`/`.mo`)

## Возможности

- Публичный сайт: главная, услуги, каталог проектов с фильтром по категориям
  и детальными страницами, новости, о компании, контакты (с формой заявки),
  вакансии, лицензии
- Переключение языка (русский / английский), с заделом на добавление новых
- Админ-панель (`/admin`, вход — `/login`) на движке
  [eres-admin](../eres-admin): новости, проекты, вакансии, заявки с сайта,
  администраторы, журнал изменений. Движок — отдельный репозиторий рядом с сайтом
  (`D:\work\kvant\eres-admin`), ставится через `requirements.txt` (`-e ../eres-admin`)
- Все тексты обёрнуты в переводимые строки — новый контент сразу готов
  к локализации

## Структура проекта

```
main.py                     # точка входа (flask run / python main.py)
website/
  __init__.py                # фабрика приложения, конфигурация, регистрация blueprint'ов
  cli.py                      # кастомные команды: create-admin, seed-projects
  database.py                  # инициализация БД (db.create_all() + лог схемы)
  models.py                    # ORM-модели: User, News, Project, ContactMessage, Post
  admin.py                     # разделы админ-панели (eres-admin): модели и поля
  forms.py                     # WTForms-формы (контакты, вход)
  languages.py                 # список языков сайта
  projects_data.py             # категории проектов (см. DESIGN.md)
  seed_projects.py             # данные для первичного заполнения каталога проектов
  email.py                     # отправка email (ежедневный отчёт по заявкам)
  logs.py                      # цветное консольное логирование
  routes/
    views.py                    # публичные маршруты
    auth.py                     # вход и выход администратора (/login, /logout)
  templates/                   # Jinja2-шаблоны
  translations/                # .po/.mo каталоги переводов
  static/                      # css/js/img/video, включая img/uploads и video/uploads
DESIGN.md                    # дизайн-система сайта: цвета, типографика, паттерны
babel.cfg                    # конфиг извлечения строк для pybabel
```

## Установка и запуск

### 1. Окружение

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. База данных

Нужен запущенный **PostgreSQL 17** с базой `kvatas` и пользователем `kyrator`,
имеющим права на неё.

Скопируй `website/.env.example` в `website/.env` и заполни:

```
PORT=5000
SECRET_KEY=<случайная строка>

DB_HOST=localhost
DB_PORT=5432
DB_NAME=kvatas
DB_USER=kyrator
DB_PASSWORD=<пароль>

MAIL_SERVER=ms7.g-cloud.by
MAIL_PORT=465
MAIL_USERNAME=admin@kvant-as.by
MAIL_PASSWORD=<пароль почтового ящика>
NOTIFICATION_EMAIL=<куда слать ежедневный отчёт по заявкам>
NOTIFICATION_TIME=08:00
SCHEDULER_ENABLED=True
```

### 3. Запуск

```powershell
python main.py
```

При первом запуске приложение само создаст все таблицы (`db.create_all()`
в `website/database.py`). Дальше:

```powershell
flask --app main.py create-admin      # заводит администратора для /admin
flask --app main.py seed-projects     # первичное заполнение каталога проектов (один раз)
```

`create-admin` спрашивает username, email и пароль в интерактивном терминале
(пароль вводится скрыто) — команду нельзя запускать через пайп или скрипт.

Сайт — `http://localhost:5000`, админ-панель — `http://localhost:5000/admin`.

## Локализация

Список языков — `website/languages.py`. Новый текст в шаблонах оборачивай в
`{{ _('...') }}`, в Python-коде (например, в формах) — `_l('...')` из
`flask_babel.lazy_gettext` (обычный `_()` там не сработает).

Обновление переводов:

```powershell
pybabel extract -F babel.cfg -k _l -o messages.pot .
pybabel update -i messages.pot -d website/translations -l en
# перевести новые строки в website/translations/en/LC_MESSAGES/messages.po
pybabel compile -d website/translations
```

Как добавить язык — см. раздел «Языки сайта» в `DESIGN.md`.

## Дизайн-система

Токены цвета/типографики, layout-паттерны и обоснования дизайнерских решений
описаны в [DESIGN.md](DESIGN.md) — начинай оттуда перед тем, как добавлять
новую страницу или компонент.

## Ежедневное уведомление о заявках

Каждая заявка (`ContactMessage`) хранит флаг `is_reviewed` («Просмотрена») —
переключается вручную в `/admin/messages`. Уведомление считает только
**непросмотренные** заявки: если их нет, письмо не отправляется. После
успешной отправки включённые в письмо заявки автоматически помечаются
просмотренными — завтра они не попадут в отчёт повторно, даже если менеджер
их ещё не открывал в админке.

Письмо уходит через отдельный почтовый ящик `admin@kvant-as.by` (SMTP,
`ms7.g-cloud.by:465`, SSL — настройки в `MAIL_*` в `.env`), не через
`info@kvant-as.by`, который показан клиентам на сайте. Получатель — адрес
из `NOTIFICATION_EMAIL` в `.env`.

**Время отправки задаётся в `.env`** (`NOTIFICATION_TIME=08:00`, формат ЧЧ:ММ).
Планировщик встроен в само приложение и включается флагом `SCHEDULER_ENABLED`:

```
NOTIFICATION_TIME=08:00
SCHEDULER_ENABLED=True   # False — планировщик выключен, письма не шлются сами
```

При `SCHEDULER_ENABLED=True` планировщик стартует автоматически при каждом
`python main.py`, в фоновом потоке — отдельно ничего запускать не нужно.
Смена `NOTIFICATION_TIME` требует перезапуска приложения, чтобы значение
перечиталось.

Это встроено в веб-сервер сознательно ради простоты: приложение сейчас
работает одним процессом (`python main.py`). Если сайт когда-нибудь станет
обслуживаться несколькими процессами/воркерами (например, под gunicorn с
`--workers > 1`), каждый из них поднимет свой планировщик и письмо уйдёт
из каждого — в таком сценарии переключись на `SCHEDULER_ENABLED=False` и
один из вариантов ниже.

**Альтернатива — отдельный процесс**, не завязанный на веб-сервер:

```powershell
flask --app main.py run-scheduler
```

Блокирующий процесс с той же логикой (ждёт `NOTIFICATION_TIME` из `.env`,
шлёт раз в сутки) — можно поставить в Планировщик заданий Windows с
триггером «При запуске компьютера».

**Или обычная разовая отправка** («есть непросмотренные — отправить сейчас»,
без учёта времени из `.env`) под внешний планировщик со своим временем в GUI:

```powershell
flask --app main.py send-daily-report
```

Windows (Планировщик заданий), ежедневно в 08:00:
- Программа: `D:\work\kvant-as-website\.venv\Scripts\flask.exe`
- Аргументы: `--app main.py send-daily-report`
- Рабочая папка: `D:\work\kvant-as-website`

Linux (cron):

```
0 8 * * * cd /path/to/kvant-as-website && /path/to/.venv/bin/flask --app main.py send-daily-report >> logs/daily-report.log 2>&1
```

## Логирование

Консольный вывод цветной (уровень, файл, трейс исключений). Запись в файл
временно отключена флагом `ENABLE_FILE_LOGGING` в `website/logs.py`.
