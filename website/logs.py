import os
import sys
import json
import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
import traceback

import colorama

colorama.init()

# Временно отключено по просьбе — записи логов в файл (logs/py-app.log) не пишутся.
# Чтобы снова включить файловый лог, поставь True.
ENABLE_FILE_LOGGING = False


class logs(logging.Formatter):
    def format(self, record):
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "file": record.filename,
            "line": record.lineno,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
        }

        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info)
            }

        if hasattr(record, 'extra'):
            log_data.update(record.extra)

        return json.dumps(log_data, ensure_ascii=False)


class ColoredConsoleFormatter(logging.Formatter):
    """Консольный формат с подсветкой уровня, имени логгера и места вызова."""

    LEVEL_COLORS = {
        logging.DEBUG: colorama.Fore.CYAN,
        logging.INFO: colorama.Fore.GREEN,
        logging.WARNING: colorama.Fore.YELLOW,
        logging.ERROR: colorama.Fore.RED,
        logging.CRITICAL: colorama.Fore.WHITE + colorama.Back.RED,
    }
    DIM = colorama.Style.DIM
    RESET = colorama.Style.RESET_ALL

    def format(self, record):
        level_color = self.LEVEL_COLORS.get(record.levelno, '')
        timestamp = self.formatTime(record, '%Y-%m-%d %H:%M:%S')
        level = f"{level_color}{record.levelname:<8}{self.RESET}"
        location = f"{self.DIM}{record.filename}:{record.lineno}{self.RESET}"
        message = record.getMessage()

        line = f"{self.DIM}{timestamp}{self.RESET} | {level} | {record.name} | {location} | {message}"

        if record.exc_info:
            line += "\n" + colorama.Fore.RED + "".join(
                traceback.format_exception(*record.exc_info)
            ) + self.RESET

        return line


def setup_logging(app):
    log_level = app.config.get('LOG_LEVEL', 'DEBUG').upper()

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level))
    console_handler.setFormatter(ColoredConsoleFormatter())
    console_handler.set_name('console_handler')

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

    if ENABLE_FILE_LOGGING:
        log_dir = "logs"
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

        log_file = os.path.join(log_dir, "py-app.log")

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level))
        file_handler.setFormatter(logs())
        file_handler.set_name('json_file_handler')
        root_logger.addHandler(file_handler)

    app.logger.handlers.clear()
    app.logger.propagate = True

    app.logger.info("=" * 60)
    app.logger.info(f"Launch time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    app.logger.info(f"Logging level: {log_level}")
    app.logger.info(f"Debug mode: {app.config.get('DEBUG', False)}")
    if ENABLE_FILE_LOGGING:
        app.logger.info(f"Logs are recorded in: logs/py-app.log")
    else:
        app.logger.warning("File logging is temporarily DISABLED (ENABLE_FILE_LOGGING=False in logs.py)")
    app.logger.info("=" * 60)


def log_with_extra(logger, level, message, **extra_fields):
    if hasattr(logger, level.lower()):
        log_method = getattr(logger, level.lower())
        extra = {}
        extra.update(extra_fields)

        log_method(message, extra={'extra': extra})
    else:
        logger.info(message, extra={'extra': extra_fields})
