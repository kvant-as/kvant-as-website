from sqlalchemy import inspect


def init_database(app):
    with app.app_context():
        try:
            from .models import User, Post, ContactMessage, News, Project, Vacancy

            from website import db
            db.create_all()

            app.logger.info(f"Connect to db: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[-1]}")

            inspector = inspect(db.engine)
            tables = inspector.get_table_names()

            # app.logger.info("Таблицы в базе данных:")
            # for table in tables:
            #     app.logger.info(f"  - {table}")
            #     columns = inspector.get_columns(table)
            #     for col in columns:
            #         app.logger.info(f"    • {col['name']}: {col['type']}")

            return True

        except Exception as e:
            app.logger.error(f"Ошибка при подключении к базе данных: {e}")
            return False
