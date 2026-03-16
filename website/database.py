import os
from sqlalchemy import inspect

def init_database(app):
    with app.app_context():
        try:
            from .models import User, Post
            
            basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
            data_dir = os.path.join(basedir, 'data')
            
            if not os.path.exists(data_dir):
                os.makedirs(data_dir)
                app.logger.info(f"Создана папка: {data_dir}")
            
            from website import db
            db.create_all()
            
            db_file = os.path.join(data_dir, 'database.db')
            app.logger.info(f"База данных успешно создана: {db_file}")
            
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            
            app.logger.info("Созданные таблицы:")
            for table in tables:
                app.logger.info(f"  - {table}")
                columns = inspector.get_columns(table)
                for col in columns:
                    app.logger.info(f"    • {col['name']}: {col['type']}")
            
            return True
            
        except Exception as e:
            app.logger.error(f"Ошибка при создании базы данных: {e}")
            return False

def add_test_data(app):
    with app.app_context():
        try:
            from .models import User, Post
            from website import db
            
            if User.query.first() is None:
                app.logger.info("Добавление тестовых данных...")
                
                user1 = User(username='john_doe', email='john@example.com')
                user2 = User(username='jane_doe', email='jane@example.com')
                
                db.session.add_all([user1, user2])
                db.session.commit()
                
                post1 = Post(
                    title='Первый пост', 
                    content='Содержание первого поста',
                    user_id=user1.id
                )
                post2 = Post(
                    title='Второй пост', 
                    content='Содержание второго поста',
                    user_id=user1.id
                )
                post3 = Post(
                    title='Пост Джейн', 
                    content='Содержание поста Джейн',
                    user_id=user2.id
                )
                
                db.session.add_all([post1, post2, post3])
                db.session.commit()
                
                app.logger.info("Тестовые данные успешно добавлены!")
                
                users = User.query.all()
                app.logger.info(f"Пользователи ({len(users)}):")
                for user in users:
                    app.logger.info(f"  - {user.username} ({user.email})")
                    app.logger.info(f"    Постов: {len(user.posts)}")
                
        except Exception as e:
            app.logger.error(f"Ошибка при добавлении тестовых данных: {e}")
            db.session.rollback()

def reset_database(app):
    with app.app_context():
        try:
            from website import db
            db.drop_all()
            app.logger.info("Все таблицы удалены")
            
            db.create_all()
            app.logger.info("Таблицы созданы заново")
            
            return True
        except Exception as e:
            app.logger.error(f"Ошибка при сбросе БД: {e}")
            return False