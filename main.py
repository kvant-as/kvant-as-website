import os
from website import create_app

app = create_app()

if __name__ == '__main__':
    debug_mode = True

    # Werkzeug в debug-режиме перезапускает процесс через reloader — сам сервер
    # реально работает только в дочернем процессе (WERKZEUG_RUN_MAIN=true).
    # Без этой проверки планировщик стартовал бы дважды: в родителе-наблюдателе
    # и в рабочем процессе. app.debug тут ещё не обновлён (это делает сам
    # app.run() ниже), поэтому сверяемся с переменной, а не с app.debug.
    if not debug_mode or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        from website.email import maybe_start_scheduler
        maybe_start_scheduler(app)

    app.run(
            host="0.0.0.0",
            port=os.getenv('PORT'),
            debug=debug_mode)
