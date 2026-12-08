from flask_babel import lazy_gettext as _l
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField
from wtforms.validators import DataRequired, Length, Email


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

