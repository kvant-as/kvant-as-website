from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from website.forms import LoginForm
from website.models import User

auth = Blueprint('auth', __name__)


def _safe_next():
    # Только относительные адреса этого сайта — чтобы ?next= нельзя было увести на чужой домен.
    target = request.args.get('next') or ''
    return target if target.startswith('/') and not target.startswith('//') else None


@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(_safe_next() or url_for('eres_admin.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            current_app.logger.info(f"Вход в админку: {user.email}")
            return redirect(_safe_next() or url_for('eres_admin.dashboard'))
        flash('Неверный email или пароль.', 'error')
    return render_template('login.html', form=form, hide_header=True, hide_footer=True)


@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))
