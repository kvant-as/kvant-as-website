import getpass

import click


def register_cli(app):
    @app.cli.command('create-admin')
    @click.option('--username', prompt=True)
    @click.option('--email', prompt=True)
    def create_admin(username, email):
        """Создать администратора: flask create-admin"""
        from website import db
        from website.models import User

        if User.query.filter((User.username == username) | (User.email == email)).first():
            click.echo('Пользователь с таким именем или email уже существует.')
            return

        password = getpass.getpass('Пароль: ')
        password_confirm = getpass.getpass('Повторите пароль: ')
        if password != password_confirm:
            click.echo('Пароли не совпадают.')
            return
        if len(password) < 8:
            click.echo('Пароль должен быть не короче 8 символов.')
            return

        user = User(username=username, email=email, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f'Администратор {username} создан.')

    @app.cli.command('reset-password')
    @click.option('--email', prompt=True)
    def reset_password(email):
        """Задать новый пароль администратору: flask reset-password"""
        from website import db
        from website.models import User

        user = User.query.filter_by(email=email.strip().lower()).first()
        if not user:
            click.echo('Пользователь с таким email не найден.')
            return

        password = getpass.getpass('Новый пароль: ')
        if password != getpass.getpass('Повторите пароль: '):
            click.echo('Пароли не совпадают.')
            return
        if len(password) < 8:
            click.echo('Пароль должен быть не короче 8 символов.')
            return

        user.set_password(password)
        db.session.commit()
        click.echo(f'Пароль для {user.email} обновлён.')

    @app.cli.command('seed-projects')
    def seed_projects():
        """Первичное заполнение таблицы проектов (один раз): flask seed-projects"""
        from website import db
        from website.models import Project
        from website.seed_projects import SEED_PROJECTS

        created = 0
        for data in SEED_PROJECTS:
            if Project.query.filter_by(slug=data['slug']).first():
                continue
            db.session.add(Project(**data))
            created += 1
        db.session.commit()
        click.echo(f'Добавлено проектов: {created} (пропущено уже существующих: {len(SEED_PROJECTS) - created}).')

    @app.cli.command('send-daily-report')
    def send_daily_report():
        """Отправить уведомление о непросмотренных заявках прямо сейчас, если они
        есть: flask send-daily-report. Для варианта «сразу и один раз» — например,
        через планировщик ОС. Для времени из .env (NOTIFICATION_TIME) — см. run-scheduler."""
        from website.email import send_daily_applications_report
        sent = send_daily_applications_report(app)
        click.echo('Письмо отправлено.' if sent else 'Непросмотренных заявок нет — письмо не отправлялось.')

    @app.cli.command('run-scheduler')
    def run_scheduler_cmd():
        """Долгоживущий процесс: ежедневно отправляет отчёт по заявкам во время
        из NOTIFICATION_TIME (.env, формат ЧЧ:ММ). Не завершается сам — держи его
        запущенным (см. README.md — «Ежедневное уведомление о заявках»)."""
        from website.email import run_scheduler
        run_scheduler(app)
