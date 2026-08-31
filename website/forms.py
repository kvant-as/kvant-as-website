from flask_babel import lazy_gettext as _l
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, PasswordField, BooleanField, SelectField, IntegerField
from wtforms.validators import DataRequired, Length, Email, Optional, NumberRange

from website.projects_data import CATEGORIES


class ContactForm(FlaskForm):
    name = StringField(
        _l('Имя'),
        validators=[DataRequired(message=_l('Укажите, как к вам обращаться.')), Length(max=120)],
    )
    contact = StringField(
        _l('Телефон или email'),
        validators=[DataRequired(message=_l('Оставьте телефон или email для связи.')), Length(max=200)],
    )
    message = TextAreaField(
        _l('Сообщение'),
        validators=[Length(max=4000)],
    )


class LoginForm(FlaskForm):
    email = StringField(
        _l('Email'),
        validators=[DataRequired(message=_l('Введите email.')), Email(message=_l('Некорректный email.'))],
    )
    password = PasswordField(
        _l('Пароль'),
        validators=[DataRequired(message=_l('Введите пароль.'))],
    )


class NewsForm(FlaskForm):
    title = StringField(_l('Заголовок'), validators=[DataRequired(), Length(max=200)])
    slug = StringField(
        _l('Адрес страницы (slug)'),
        validators=[DataRequired(), Length(max=220)],
        description=_l('Латиницей, через дефис — попадёт в адрес /news/<slug>'),
    )
    excerpt = StringField(_l('Краткое описание'), validators=[Optional(), Length(max=400)])
    content = TextAreaField(_l('Текст новости'), validators=[DataRequired()])
    cover_image = FileField(
        _l('Обложка'),
        validators=[FileAllowed(['jpg', 'jpeg', 'png', 'webp'], message=_l('Только изображения JPG, PNG или WebP.'))],
    )
    is_published = BooleanField(_l('Опубликовано'), default=False)


class ProjectForm(FlaskForm):
    name = StringField(_l('Название'), validators=[DataRequired(), Length(max=200)])
    slug = StringField(
        _l('Адрес страницы (slug)'),
        validators=[DataRequired(), Length(max=220)],
        description=_l('Латиницей, через дефис — попадёт в адрес /projects/<slug>'),
    )
    category = SelectField(_l('Категория'), choices=CATEGORIES, validators=[DataRequired()])
    summary = StringField(_l('Краткое описание'), validators=[Optional(), Length(max=300)])
    description = TextAreaField(_l('Подробное описание'), validators=[Optional()])
    image = FileField(
        _l('Фото'),
        validators=[FileAllowed(['jpg', 'jpeg', 'png', 'webp'], message=_l('Только изображения JPG, PNG или WebP.'))],
    )
    video = FileField(
        _l('Видео (показывается при наведении)'),
        validators=[FileAllowed(['mp4', 'webm'], message=_l('Только видео MP4 или WebM.'))],
    )
    is_featured = BooleanField(_l('Показывать на главной'), default=False)
    sort_order = IntegerField(_l('Порядок сортировки'), default=0, validators=[Optional(), NumberRange(min=0, max=9999)])


class VacancyForm(FlaskForm):
    title = StringField(_l('Должность'), validators=[DataRequired(), Length(max=200)])
    description = TextAreaField(_l('Описание вакансии'), validators=[Optional()])
    is_active = BooleanField(_l('Показывать на сайте'), default=True)
    sort_order = IntegerField(_l('Порядок сортировки'), default=0, validators=[Optional(), NumberRange(min=0, max=9999)])
