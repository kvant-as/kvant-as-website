# Категории проектов — небольшой фиксированный список, поэтому это простая
# Python-константа, а не отдельная таблица в БД (сами проекты — в website.models.Project).
# Чтобы добавить категорию, допиши строку сюда — значения выпадающего списка в админке
# и фильтр на /projects берут список отсюда автоматически.

from flask_babel import lazy_gettext as _l

CATEGORIES = [
    ('asu', _l('АСУ ТП')),
    ('cabinets', _l('Шкафы автоматики')),
    ('dental', _l('Стоматология')),
    ('webapps', _l('Веб-приложения')),
]


def get_category_label(code):
    for key, label in CATEGORIES:
        if key == code:
            return label
    return code
