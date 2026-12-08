# Единый список языков сайта. Чтобы добавить новый язык:
#   1. Добавь строку сюда, например 'be': 'Беларуская'.
#   2. pybabel init -i messages.pot -d website/translations -l be
#   3. Переведи website/translations/be/LC_MESSAGES/messages.po
#   4. pybabel compile -d website/translations
# Больше никакие файлы менять не нужно — переключатель в шапке и роут /lang/<code>
# подхватывают список отсюда автоматически.
LANGUAGES = {
    'ru': 'Русский',
    'be': 'Беларуская',
    'en': 'English',
}

DEFAULT_LANGUAGE = 'ru'
