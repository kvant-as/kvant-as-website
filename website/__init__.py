import os
from dotenv import load_dotenv
from urllib.parse import quote_plus

from flask import Flask, render_template, request, session
from flask.sessions import SecureCookieSessionInterface
from flask_babel import Babel
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_migrate import Migrate

from flask_wtf.csrf import CSRFProtect
from website.logs import setup_logging
from website.languages import LANGUAGES, DEFAULT_LANGUAGE

# Явный путь вместо load_dotenv() без аргументов: поиск .env по вызывающему фрейму
# ненадёжен — в части сценариев запуска (например, через `flask` CLI) не находит
# website/.env вовсе, и переменные (включая DB_PASSWORD) тихо остаются пустыми.
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()
babel = Babel()

login_manager.login_view = 'auth.login'
login_manager.login_message = 'Войдите, чтобы открыть эту страницу.'
login_manager.login_message_category = 'error'

def get_locale():
    # Язык, явно выбранный через переключатель в шапке (хранится в сессии — то есть
    # только если посетитель согласился на cookie). Иначе — всегда русский,
    # независимо от языка браузера.
    lang = session.get('lang')
    if lang in LANGUAGES:
        return lang
    return DEFAULT_LANGUAGE


# Согласие на cookie: баннер (static/js/cookie.js) ставит cookie_consent=1 после «Принять».
# Пока его нет, сервер не сохраняет сессионную cookie вовсе (и удаляет оставшуюся),
# то есть в браузере посетителя ничего не хранится.
CONSENT_COOKIE = 'cookie_consent'


def has_cookie_consent():
    return request.cookies.get(CONSENT_COOKIE) == '1'


class ConsentSessionInterface(SecureCookieSessionInterface):
    def save_session(self, app, session, response):
        if has_cookie_consent():
            return super().save_session(app, session, response)
        name = self.get_cookie_name(app)
        if name in request.cookies:
            response.delete_cookie(
                name,
                domain=self.get_cookie_domain(app),
                path=self.get_cookie_path(app),
            )

def build_database_uri():
    user = quote_plus(os.getenv('DB_USER', 'kyrator'))
    password = quote_plus(os.getenv('DB_PASSWORD', ''))
    host = os.getenv('DB_HOST', 'localhost')
    port = os.getenv('DB_PORT', '5432')
    name = os.getenv('DB_NAME', 'kvatas')
    return f'postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}'

def create_app():
    app = Flask(__name__, static_url_path='/static')
    basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    static_dir = os.path.join(basedir, 'website', 'static')

    app.config.update(
        SECRET_KEY=os.getenv('SECRET_KEY'),
        SQLALCHEMY_DATABASE_URI=build_database_uri(),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        BABEL_TRANSLATION_DIRECTORIES=os.path.join(basedir, 'website', 'translations'),
        SESSION_SQLALCHEMY=db,
        SESSION_PERMANENT=True,
        FLASK_ADMIN_SWATCH='cosmo',
        BABEL_DEFAULT_LOCALE=DEFAULT_LANGUAGE,
        SEND_FILE_MAX_AGE_DEFAULT=0,
        UPLOAD_FOLDER=os.path.join(static_dir, 'img', 'uploads'),
    )

    app.session_interface = ConsentSessionInterface()

    db.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    login_manager.init_app(app)
    babel.init_app(app, locale_selector=get_locale)
    csrf.init_app(app)
    setup_logging(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_languages():
        return {
            'available_languages': LANGUAGES,
            'current_language': get_locale(),
        }

    from .projects_data import get_category_label, CATEGORIES
    app.jinja_env.globals['get_category_label'] = get_category_label
    app.jinja_env.globals['PROJECT_CATEGORIES'] = CATEGORIES

    from .routes.views import views
    app.register_blueprint(views, url_prefix='/')

    from .routes.auth import auth
    app.register_blueprint(auth)

    # Админ-панель — движок eres-admin (отдельный репозиторий), разделы описаны в website/admin.py.
    from .admin import init_admin
    init_admin(app)

    from .cli import register_cli
    register_cli(app)

    with app.app_context():
        from .database import init_database
        init_database(app)

    @app.route('/static/<path:filename>')
    def custom_static(filename):
        from flask import send_from_directory
        return send_from_directory(app.static_folder, filename)

    @app.after_request
    def after_request(response):
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        response.headers.remove('X-Frame-Options')
        return response

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html', hide_header=True, hide_footer=True), 404

    return app
