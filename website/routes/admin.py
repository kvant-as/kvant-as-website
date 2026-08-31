from functools import wraps

from flask import (
    Blueprint, render_template, redirect, url_for, flash, request, abort, current_app
)
from flask_login import login_user, logout_user, login_required, current_user

from website import db
from website.forms import LoginForm, NewsForm, ProjectForm, VacancyForm
from website.models import User, News, Project, ContactMessage, Vacancy
from website.time import TimeByMinsk
from website.uploads import save_upload

admin = Blueprint('admin', __name__, template_folder='../templates/admin')


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('admin.login', next=request.path))
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@admin.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('admin.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            current_app.logger.info(f"Вход в админку: {user.email}")
            next_url = request.args.get('next')
            return redirect(next_url or url_for('admin.dashboard'))
        flash('Неверный email или пароль.', 'error')
    return render_template('admin/login.html', form=form)


@admin.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('admin.login'))


@admin.route('/')
@admin_required
def dashboard():
    stats = {
        'news_count': News.query.count(),
        'projects_count': Project.query.count(),
        'messages_count': ContactMessage.query.count(),
        'unreviewed_count': ContactMessage.query.filter_by(is_reviewed=False).count(),
    }
    recent_messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(5).all()
    return render_template('admin/dashboard.html', stats=stats, recent_messages=recent_messages)


# ---------- Новости ----------

@admin.route('/news')
@admin_required
def news_list():
    items = News.query.order_by(News.created_at.desc()).all()
    return render_template('admin/news_list.html', items=items)


@admin.route('/news/new', methods=['GET', 'POST'])
@admin_required
def news_new():
    form = NewsForm()
    if form.validate_on_submit():
        if News.query.filter_by(slug=form.slug.data).first():
            flash('Такой адрес страницы (slug) уже занят.', 'error')
        else:
            item = News(
                title=form.title.data.strip(),
                slug=form.slug.data.strip(),
                excerpt=form.excerpt.data.strip() if form.excerpt.data else None,
                content=form.content.data,
                is_published=form.is_published.data,
                author_id=current_user.id,
            )
            if form.is_published.data:
                item.published_at = TimeByMinsk()
            uploaded = save_upload(form.cover_image.data, kind='img')
            if uploaded:
                item.cover_image = uploaded
            db.session.add(item)
            db.session.commit()
            flash('Новость создана.', 'success')
            return redirect(url_for('admin.news_list'))
    return render_template('admin/news_form.html', form=form, item=None)


@admin.route('/news/<int:item_id>/edit', methods=['GET', 'POST'])
@admin_required
def news_edit(item_id):
    item = News.query.get_or_404(item_id)
    form = NewsForm(obj=item)
    if form.validate_on_submit():
        existing = News.query.filter_by(slug=form.slug.data).first()
        if existing and existing.id != item.id:
            flash('Такой адрес страницы (slug) уже занят.', 'error')
        else:
            was_published = item.is_published
            item.title = form.title.data.strip()
            item.slug = form.slug.data.strip()
            item.excerpt = form.excerpt.data.strip() if form.excerpt.data else None
            item.content = form.content.data
            item.is_published = form.is_published.data
            if form.is_published.data and not was_published:
                item.published_at = TimeByMinsk()
            uploaded = save_upload(form.cover_image.data, kind='img')
            if uploaded:
                item.cover_image = uploaded
            db.session.commit()
            flash('Новость обновлена.', 'success')
            return redirect(url_for('admin.news_list'))
    return render_template('admin/news_form.html', form=form, item=item)


@admin.route('/news/<int:item_id>/delete', methods=['POST'])
@admin_required
def news_delete(item_id):
    item = News.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Новость удалена.', 'success')
    return redirect(url_for('admin.news_list'))


# ---------- Проекты ----------

@admin.route('/projects')
@admin_required
def projects_list():
    items = Project.query.order_by(Project.sort_order, Project.created_at.desc()).all()
    return render_template('admin/projects_list.html', items=items)


@admin.route('/projects/new', methods=['GET', 'POST'])
@admin_required
def projects_new():
    form = ProjectForm()
    if form.validate_on_submit():
        if Project.query.filter_by(slug=form.slug.data).first():
            flash('Такой адрес страницы (slug) уже занят.', 'error')
        else:
            item = Project(
                name=form.name.data.strip(),
                slug=form.slug.data.strip(),
                category=form.category.data,
                summary=form.summary.data.strip() if form.summary.data else None,
                description=form.description.data,
                is_featured=form.is_featured.data,
                sort_order=form.sort_order.data or 0,
            )
            image = save_upload(form.image.data, kind='img')
            if image:
                item.image = image
            video = save_upload(form.video.data, kind='video')
            if video:
                item.video = video
            db.session.add(item)
            db.session.commit()
            flash('Проект создан.', 'success')
            return redirect(url_for('admin.projects_list'))
    return render_template('admin/project_form.html', form=form, item=None)


@admin.route('/projects/<int:item_id>/edit', methods=['GET', 'POST'])
@admin_required
def projects_edit(item_id):
    item = Project.query.get_or_404(item_id)
    form = ProjectForm(obj=item)
    if form.validate_on_submit():
        existing = Project.query.filter_by(slug=form.slug.data).first()
        if existing and existing.id != item.id:
            flash('Такой адрес страницы (slug) уже занят.', 'error')
        else:
            item.name = form.name.data.strip()
            item.slug = form.slug.data.strip()
            item.category = form.category.data
            item.summary = form.summary.data.strip() if form.summary.data else None
            item.description = form.description.data
            item.is_featured = form.is_featured.data
            item.sort_order = form.sort_order.data or 0
            image = save_upload(form.image.data, kind='img')
            if image:
                item.image = image
            video = save_upload(form.video.data, kind='video')
            if video:
                item.video = video
            db.session.commit()
            flash('Проект обновлён.', 'success')
            return redirect(url_for('admin.projects_list'))
    return render_template('admin/project_form.html', form=form, item=item)


@admin.route('/projects/<int:item_id>/delete', methods=['POST'])
@admin_required
def projects_delete(item_id):
    item = Project.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Проект удалён.', 'success')
    return redirect(url_for('admin.projects_list'))


# ---------- Заявки с сайта ----------

@admin.route('/messages')
@admin_required
def messages_list():
    items = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template('admin/messages_list.html', items=items)


@admin.route('/messages/<int:item_id>/toggle-reviewed', methods=['POST'])
@admin_required
def messages_toggle_reviewed(item_id):
    item = ContactMessage.query.get_or_404(item_id)
    item.is_reviewed = not item.is_reviewed
    db.session.commit()
    return redirect(url_for('admin.messages_list'))


# ---------- Вакансии ----------

@admin.route('/vacancies')
@admin_required
def vacancies_list():
    items = Vacancy.query.order_by(Vacancy.sort_order, Vacancy.created_at.desc()).all()
    return render_template('admin/vacancies_list.html', items=items)


@admin.route('/vacancies/new', methods=['GET', 'POST'])
@admin_required
def vacancies_new():
    form = VacancyForm()
    if form.validate_on_submit():
        item = Vacancy(
            title=form.title.data.strip(),
            description=form.description.data,
            is_active=form.is_active.data,
            sort_order=form.sort_order.data or 0,
        )
        db.session.add(item)
        db.session.commit()
        flash('Вакансия создана.', 'success')
        return redirect(url_for('admin.vacancies_list'))
    return render_template('admin/vacancy_form.html', form=form, item=None)


@admin.route('/vacancies/<int:item_id>/edit', methods=['GET', 'POST'])
@admin_required
def vacancies_edit(item_id):
    item = Vacancy.query.get_or_404(item_id)
    form = VacancyForm(obj=item)
    if form.validate_on_submit():
        item.title = form.title.data.strip()
        item.description = form.description.data
        item.is_active = form.is_active.data
        item.sort_order = form.sort_order.data or 0
        db.session.commit()
        flash('Вакансия обновлена.', 'success')
        return redirect(url_for('admin.vacancies_list'))
    return render_template('admin/vacancy_form.html', form=form, item=item)


@admin.route('/vacancies/<int:item_id>/delete', methods=['POST'])
@admin_required
def vacancies_delete(item_id):
    item = Vacancy.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Вакансия удалена.', 'success')
    return redirect(url_for('admin.vacancies_list'))
