import logging
import os
import smtplib
import socket
import time as time_module
from datetime import timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate

log = logging.getLogger('website.email')

# (порт, режим) в порядке попытки: сначала то, что задано в MAIL_PORT (по
# умолчанию 465 — SSL сразу), затем автоматический запасной вариант (587 —
# STARTTLS). Если один порт заблокирован файрволом/провайдером, а другой
# открыт, письмо всё равно уйдёт без правки .env.
_PORT_MODES = {465: 'ssl', 587: 'starttls', 25: 'starttls'}
RETRIES_PER_PORT = 2
RETRY_DELAY_SECONDS = 4


def _mask_email(address):
    """Не светим адрес целиком в логах — только первые символы локальной части."""
    if not address or '@' not in address:
        return address
    local, domain = address.split('@', 1)
    shown = local[:2]
    return f"{shown}{'*' * max(len(local) - len(shown), 1)}@{domain}"


def _send_via(host, port, mode, username, password, msg, recipient):
    if mode == 'ssl':
        server = smtplib.SMTP_SSL(host, port, timeout=20)
    else:
        server = smtplib.SMTP(host, port, timeout=20)
        server.starttls()
    try:
        server.ehlo()
        server.login(username, password)
        server.sendmail(username, [recipient], msg.as_string())
    finally:
        try:
            server.quit()
        except Exception:
            pass


def send_email(subject, body, to_address=None):
    """Отправляет письмо через отдельный почтовый ящик уведомлений (MAIL_* в .env) —
    он не связан с адресом info@kvant-as.by, который показан на сайте для клиентов.

    Перебирает порт из MAIL_PORT и запасной (465↔587), с несколькими попытками
    на каждый — так письмо доходит, даже если один из портов временно
    заблокирован сетью. Ошибку авторизации (неверный пароль) не ретраит и не
    пробует другой порт — смена порта её не исправит.
    """
    server = os.getenv('MAIL_SERVER')
    primary_port = int(os.getenv('MAIL_PORT', '465'))
    username = os.getenv('MAIL_USERNAME')
    password = os.getenv('MAIL_PASSWORD')
    recipient = to_address or os.getenv('NOTIFICATION_EMAIL')

    missing = [
        name for name, value in [
            ('MAIL_SERVER', server), ('MAIL_USERNAME', username),
            ('MAIL_PASSWORD', password), ('NOTIFICATION_EMAIL', recipient),
        ] if not value
    ]
    if missing:
        raise RuntimeError(f"Не заданы переменные окружения: {', '.join(missing)} (см. website/.env)")

    msg = MIMEMultipart()
    msg['From'] = username
    msg['To'] = recipient
    msg['Subject'] = subject
    msg['Date'] = formatdate(localtime=True)
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    fallback_port = 587 if primary_port != 587 else 465
    ports_to_try = [primary_port, fallback_port]

    masked_to = _mask_email(recipient)
    masked_from = _mask_email(username)
    last_error = None

    for port in ports_to_try:
        mode = _PORT_MODES.get(port, 'starttls')
        for attempt in range(1, RETRIES_PER_PORT + 1):
            try:
                log.info(f"Отправка письма {masked_from} -> {masked_to} через {server}:{port} ({mode}), попытка {attempt}/{RETRIES_PER_PORT}.")
                _send_via(server, port, mode, username, password, msg, recipient)
                log.info(f"Письмо отправлено: {masked_from} -> {masked_to} (порт {port}).")
                return
            except smtplib.SMTPAuthenticationError as e:
                log.error(f"Ошибка авторизации SMTP ({masked_from}): {e}")
                raise
            except (smtplib.SMTPException, socket.error, socket.timeout, OSError) as e:
                last_error = e
                log.warning(f"Порт {port} ({mode}), попытка {attempt}/{RETRIES_PER_PORT} не удалась: {e}")
                if attempt < RETRIES_PER_PORT:
                    time_module.sleep(RETRY_DELAY_SECONDS)

    raise RuntimeError(f"Не удалось отправить письмо ни через один порт ({ports_to_try}): {last_error}") from last_error


def send_daily_applications_report(app):
    """Считает непросмотренные заявки с сайта (ContactMessage.is_reviewed == False).
    Если таких нет — письмо НЕ отправляется. Письмо НЕ помечает заявки
    просмотренными — это поле меняется только вручную администратором в
    /admin/messages. Поэтому одна и та же непросмотренная заявка будет
    попадать в отчёт каждый день, пока её не отметят в админке.
    """
    from website.models import ContactMessage

    messages = (
        ContactMessage.query
        .filter_by(is_reviewed=False)
        .order_by(ContactMessage.created_at.desc())
        .all()
    )

    if not messages:
        app.logger.info("Ежедневный отчёт по заявкам: непросмотренных заявок нет, письмо не отправляется.")
        return False

    lines = [f"Непросмотренных заявок с сайта: {len(messages)}.", ""]
    for m in messages:
        lines.append(f"— {m.name} ({m.contact}), {m.created_at.strftime('%d.%m.%Y %H:%M')}")
        if m.message:
            lines.append(f"  {m.message}")
        lines.append("")

    try:
        send_email(
            subject=f"Квант-АС: {len(messages)} непросмотренных заявок с сайта",
            body="\n".join(lines),
        )
    except Exception as e:
        app.logger.error(f"Не удалось отправить ежедневный отчёт по заявкам: {e}")
        raise

    app.logger.info(f"Ежедневный отчёт по заявкам отправлен: {len(messages)} шт. (статус «просмотрена» не менялся).")
    return True


def _parse_notification_time():
    """NOTIFICATION_TIME в .env, формат ЧЧ:ММ (например 08:00). Если не задано
    или указано некорректно — по умолчанию 08:00."""
    raw = (os.getenv('NOTIFICATION_TIME') or '08:00').strip()
    try:
        hour, minute = raw.split(':')
        return int(hour), int(minute)
    except (ValueError, AttributeError):
        return 8, 0


def run_scheduler(app):
    """Раз в сутки, во время из NOTIFICATION_TIME (.env), отправляет отчёт по
    непросмотренным заявкам. Блокирующий бесконечный цикл. Смена времени в
    .env требует перезапуска приложения, чтобы значение перечиталось.
    """
    from website.time import TimeByMinsk

    hour, minute = _parse_notification_time()
    app.logger.info(f"Планировщик запущен: ежедневная отправка отчёта в {hour:02d}:{minute:02d}.")

    while True:
        now = TimeByMinsk()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        sleep_seconds = (target - now).total_seconds()
        app.logger.info(f"Следующая отправка отчёта: {target.strftime('%d.%m.%Y %H:%M')} (через {int(sleep_seconds // 60)} мин).")
        time_module.sleep(sleep_seconds)

        with app.app_context():
            try:
                send_daily_applications_report(app)
            except Exception as e:
                app.logger.error(f"Ошибка в планировщике ежедневного отчёта: {e}")


def maybe_start_scheduler(app):
    """Если SCHEDULER_ENABLED=True в .env — запускает run_scheduler в фоновом
    потоке-демоне прямо внутри процесса приложения. Вызывать только из точки
    входа (main.py) после старта сервера, а не из create_app() — иначе каждая
    служебная CLI-команда (flask create-admin и т.п.), которая тоже создаёт
    app через импорт main.py, поднимала бы свой дублирующий планировщик.

    Раз поток фоновый и живёт внутри одного процесса — если сайт когда-нибудь
    станет обслуживаться несколькими процессами/воркерами, письмо будет уходить
    из каждого. Для такого сценария лучше вернуться к отдельному процессу
    (`flask run-scheduler`, CLI-команда всё ещё есть) или к внешнему cron.
    """
    import threading

    enabled = (os.getenv('SCHEDULER_ENABLED') or '').strip().lower() in ('true', '1', 'yes')
    if not enabled:
        app.logger.info("Встроенный планировщик отчётов выключен (SCHEDULER_ENABLED=False в .env).")
        return

    thread = threading.Thread(target=run_scheduler, args=(app,), daemon=True, name='daily-report-scheduler')
    thread.start()
    app.logger.info("Встроенный планировщик отчётов включён и запущен в фоновом потоке.")
