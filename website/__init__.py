import os
from dotenv import load_dotenv

from flask import Flask, render_template
from flask_babel import Babel
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_migrate import Migrate

from flask_wtf.csrf import CSRFProtect
from website.logs import setup_logging

load_dotenv()

DB_NAME = "database.db"

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()
babel = Babel()

def create_app():
    app = Flask(__name__, static_url_path='/static')
    basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    
    app.config.update(
        SECRET_KEY=os.getenv('SECRET_KEY'),
        SQLALCHEMY_DATABASE_URI=f'sqlite:///' + os.path.join(basedir, 'data', 'database.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        BABEL_TRANSLATION_DIRECTORIES='translations',
        SESSION_SQLALCHEMY=db,
        SESSION_PERMANENT=True,
        FLASK_ADMIN_SWATCH='cosmo',
        BABEL_DEFAULT_LOCALE='ru',
        SEND_FILE_MAX_AGE_DEFAULT=0,
    )

    db.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    csrf.init_app(app)
    setup_logging(app)

    from .routes.views import views
    app.register_blueprint(views, url_prefix='/')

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
        return render_template('404.html', hide_header=True), 404
    
    return app