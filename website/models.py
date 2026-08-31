from flask_login import UserMixin

from website import db, bcrypt
from .time import TimeByMinsk


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=TimeByMinsk)

    def set_password(self, raw_password):
        self.password_hash = bcrypt.generate_password_hash(raw_password).decode('utf-8')

    def check_password(self, raw_password):
        return bcrypt.check_password_hash(self.password_hash, raw_password)

    def __repr__(self):
        return f'<User {self.username}>'


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=TimeByMinsk)

    user = db.relationship('User', backref=db.backref('posts', lazy=True))


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    contact = db.Column(db.String(200), nullable=False)  # телефон или email — как оставил заявитель
    message = db.Column(db.Text)
    is_reviewed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=TimeByMinsk)

    def __repr__(self):
        return f'<ContactMessage {self.name!r} {self.created_at}>'


class News(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    excerpt = db.Column(db.String(400))
    content = db.Column(db.Text, nullable=False)
    cover_image = db.Column(db.String(255))  # имя файла в static/img/uploads/
    is_published = db.Column(db.Boolean, default=False, nullable=False)
    published_at = db.Column(db.DateTime)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=TimeByMinsk)
    updated_at = db.Column(db.DateTime, default=TimeByMinsk, onupdate=TimeByMinsk)

    author = db.relationship('User', backref=db.backref('news_items', lazy=True))

    def __repr__(self):
        return f'<News {self.slug!r}>'


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    category = db.Column(db.String(40), nullable=False)  # ключ из website.projects_data.CATEGORIES
    name = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.String(300))
    description = db.Column(db.Text)
    image = db.Column(db.String(255))  # имя файла в static/img/begin-page/ (или uploads/)
    video = db.Column(db.String(255))  # имя файла в static/video/begin-page/ (или uploads/)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=TimeByMinsk)
    updated_at = db.Column(db.DateTime, default=TimeByMinsk, onupdate=TimeByMinsk)

    def __repr__(self):
        return f'<Project {self.slug!r}>'


class Vacancy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=TimeByMinsk)
    updated_at = db.Column(db.DateTime, default=TimeByMinsk, onupdate=TimeByMinsk)

    def __repr__(self):
        return f'<Vacancy {self.title!r}>'
