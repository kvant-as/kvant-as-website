"""Админ-панель сайта на движке eres-admin (отдельный репозиторий eres-admin).

Здесь только описание разделов: какие модели показывать и какие поля редактировать.
Списки, формы, журнал изменений и обзор рисует сам движок.
"""
import os
import uuid

from flask import current_app, url_for
from flask_login import current_user

from eres_admin import AdminSite, Field as F

from website import bcrypt, db
from website.models import ContactMessage, News, Project, User, Vacancy
from website.projects_data import CATEGORIES
from website.time import TimeByMinsk

site = AdminSite(
    brand="Квант-АС",
    db=db,
    code="kvant",
    site_endpoint="views.begin_page",
    login_endpoint="auth.login",
    logout_endpoint="auth.logout",
    now=TimeByMinsk,
)


def _store_upload(obj, attr, kind):
    """Движок кладёт новый файл в static/<kind>/ под исходным именем. Сайт же хранит
    загрузки в static/<kind>/uploads/ под случайным именем, а в БД — путь 'uploads/<имя>'
    (шаблоны строят адрес как url_for('static', filename=kind + '/' + значение)).
    Переносим только что загруженный файл туда; старые значения уже содержат '/'."""
    value = getattr(obj, attr)
    if not value or '/' in value:
        return
    src = os.path.join(current_app.static_folder, kind, value)
    if not os.path.isfile(src):
        return
    folder = os.path.join(current_app.static_folder, kind, 'uploads')
    os.makedirs(folder, exist_ok=True)
    name = uuid.uuid4().hex + os.path.splitext(value)[1].lower()
    os.replace(src, os.path.join(folder, name))
    setattr(obj, attr, f'uploads/{name}')


def _news_on_save(obj, creating):
    _store_upload(obj, 'cover_image', 'img')
    if obj.is_published and not obj.published_at:
        obj.published_at = TimeByMinsk()
    if creating and not obj.author_id and current_user.is_authenticated:
        obj.author_id = current_user.id


def _project_on_save(obj, creating):
    _store_upload(obj, 'image', 'img')
    _store_upload(obj, 'video', 'video')
    if obj.sort_order is None:
        obj.sort_order = 0


def _vacancy_on_save(obj, creating):
    if obj.sort_order is None:
        obj.sort_order = 0


def _hash_password(raw):
    return bcrypt.generate_password_hash(raw).decode('utf-8')


SLUG_HELP = "Латиницей, через дефис — попадёт в адрес страницы"

site.register(
    News, key="news", name="Новости", group="Контент", icon="news",
    list_display=["id", "title", ("slug", "Адрес"), ("published_at", "Опубликована")],
    list_badges=[("is_published", "Опубликовано")],
    search=["title", "slug", "excerpt"],
    order_by="-created_at",
    on_save=_news_on_save,
    fields=[
        F("title", "Заголовок", required=True),
        F("slug", "Адрес страницы (slug)", required=True, help=SLUG_HELP + " /news/<slug>"),
        F("excerpt", "Краткое описание"),
        F("content", "Текст новости", type="text", required=True, rows=14),
        F("cover_image", "Обложка", type="file", accept="image/*", upload_to="static/img", section="Обложка"),
        F("is_published", "Опубликовано", type="bool", section="Публикация"),
        F("published_at", "Дата публикации", type="datetime", section="Публикация",
          help="Заполнится сама при первой публикации"),
    ],
)

site.register(
    Project, key="projects", name="Проекты", group="Контент", icon="grid",
    list_display=["id", "name", ("category", "Категория"), ("sort_order", "Порядок")],
    list_badges=[("is_featured", "На главной")],
    search=["name", "slug", "summary"],
    order_by="sort_order",
    on_save=_project_on_save,
    fields=[
        F("name", "Название", required=True),
        F("slug", "Адрес страницы (slug)", required=True, help=SLUG_HELP + " /projects/<slug>"),
        F("category", "Категория", type="select", required=True, blank=False,
          choices=[(code, str(label)) for code, label in CATEGORIES]),
        F("summary", "Краткое описание"),
        F("description", "Подробное описание", type="text", rows=12),
        F("image", "Фото", type="file", accept="image/*", upload_to="static/img", section="Медиа"),
        F("video", "Видео (показывается при наведении)", type="file", accept="video/mp4,video/webm",
          upload_to="static/video", section="Медиа"),
        F("is_featured", "Показывать на главной", type="bool", section="Показ"),
        F("sort_order", "Порядок сортировки", type="int", default=0, section="Показ"),
    ],
)

site.register(
    Vacancy, key="vacancies", name="Вакансии", group="Контент", icon="clipboard",
    list_display=["id", ("title", "Должность"), ("sort_order", "Порядок")],
    list_badges=[("is_active", "На сайте")],
    search=["title"],
    order_by="sort_order",
    on_save=_vacancy_on_save,
    fields=[
        F("title", "Должность", required=True),
        F("description", "Описание вакансии", type="text", rows=10),
        F("is_active", "Показывать на сайте", type="bool", default=True),
        F("sort_order", "Порядок сортировки", type="int", default=0),
    ],
)

site.register(
    ContactMessage, key="messages", name="Заявки с сайта", group="Заявки", icon="message",
    stat_label="Заявки",
    list_display=["id", ("name", "Имя"), ("contact", "Контакт"), ("created_at", "Получена")],
    list_badges=[("is_reviewed", "Просмотрена")],
    search=["name", "contact", "message"],
    order_by="-created_at",
    can_create=False,
    fields=[
        F("name", "Имя", readonly=True),
        F("contact", "Телефон или email", readonly=True),
        F("message", "Сообщение", readonly=True),
        F("created_at", "Получена", readonly=True),
        F("is_reviewed", "Просмотрена", type="bool"),
    ],
)

site.register(
    User, key="users", name="Администраторы", group="Служебные", icon="users",
    list_display=["id", ("username", "Имя пользователя"), "email", ("created_at", "Создан")],
    list_badges=[("is_admin", "Админ")],
    search=["username", "email"],
    fields=[
        F("username", "Имя пользователя", required=True),
        F("email", "Email", type="email", required=True),
        F("password_hash", "Пароль", type="password", skip_if_blank=True, transform=_hash_password,
          help="Оставьте пустым, чтобы не менять"),
        F("is_admin", "Доступ в админку", type="bool", default=True),
    ],
)


def _unreviewed_messages():
    rows = ContactMessage.query.filter_by(is_reviewed=False) \
        .order_by(ContactMessage.created_at.desc()).limit(6).all()
    return [{
        "title": m.name,
        "subtitle": m.contact,
        "meta": m.created_at.strftime('%d.%m.%Y %H:%M') if m.created_at else '',
        "unread": True,
        "url": url_for('eres_admin.edit_view', key='messages', pk=m.id),
    } for m in rows]


site.dashboard(
    greeting_attr="username",
    stats=["messages", "news", "projects", "vacancies"],
    panels=[{
        "title": "Новые заявки",
        "rows": _unreviewed_messages,
        "empty": "Непросмотренных заявок нет",
        "more_endpoint": None,
        "more_url": None,
    }],
    charts=[{"title": "Заявки по дням", "model": ContactMessage, "date_attr": "created_at", "days": 14}],
)


def init_admin(app):
    site.init_app(app)
