import os
import uuid

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


def save_upload(file_storage, kind='img'):
    """Сохраняет загруженный файл в static/<kind>/uploads/ под уникальным именем.
    Возвращает путь относительно static/<kind>/ (например 'uploads/ab12cd.jpg'),
    который одинаково подходит и для новых загрузок, и для уже лежащих в
    static/img/begin-page/ файлов — везде используется url_for('static', filename='img/' + path).

    На форме редактирования WTForms заполняет FileField значением из obj=item
    (обычной строкой — именем уже сохранённого файла), а не FileStorage. Если
    пользователь не выбрал новый файл, form.<field>.data остаётся этой строкой —
    поэтому здесь явно проверяем тип, а не просто truthy-значение.
    """
    if not isinstance(file_storage, FileStorage) or not file_storage.filename:
        return None

    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    unique_name = f"{uuid.uuid4().hex}.{ext}" if ext else uuid.uuid4().hex

    folder = os.path.join(current_app.static_folder, kind, 'uploads')
    os.makedirs(folder, exist_ok=True)
    file_storage.save(os.path.join(folder, unique_name))

    return f'uploads/{unique_name}'
