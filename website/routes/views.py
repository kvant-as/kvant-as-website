from flask import (
    Blueprint, current_app, logging, render_template, redirect, url_for, flash,
    session, request, abort
)

from website import db
from website.forms import ContactForm
from website.models import ContactMessage, Project, News, Vacancy
from website.languages import LANGUAGES
from website.projects_data import CATEGORIES

views = Blueprint('views', __name__)

@views.route('/lang/<lang_code>')
def set_language(lang_code):
    if lang_code in LANGUAGES:
        session['lang'] = lang_code
    # возвращаем туда, откуда переключили язык, а не всегда на главную
    return redirect(request.referrer or url_for('views.begin_page'))

@views.route('/')
def begin_page():
    featured_projects = Project.query.filter_by(is_featured=True).order_by(Project.sort_order).all()
    latest_news = News.query.filter_by(is_published=True).order_by(News.published_at.desc()).first()
    return render_template('begin.html', featured_projects=featured_projects, latest_news=latest_news)

@views.route('/about')
def about_page():
    return render_template('about.html')

@views.route('/services')
def services_page():
    return render_template('services.html')

@views.route('/projects')
def projects_page():
    projects = Project.query.order_by(Project.sort_order, Project.created_at.desc()).all()
    return render_template('projects.html', categories=CATEGORIES, projects=projects)

@views.route('/projects/<slug>')
def project_detail_page(slug):
    project = Project.query.filter_by(slug=slug).first()
    if project is None:
        abort(404)
    others = (
        Project.query
        .filter(Project.category == project.category, Project.slug != slug)
        .order_by(Project.sort_order)
        .limit(3)
        .all()
    )
    return render_template('project_detail.html', project=project, others=others)

@views.route('/news')
def news_page():
    items = News.query.filter_by(is_published=True).order_by(News.published_at.desc()).all()
    return render_template('news.html', items=items)

@views.route('/news/<slug>')
def news_detail_page(slug):
    item = News.query.filter_by(slug=slug, is_published=True).first()
    if item is None:
        abort(404)
    others = (
        News.query
        .filter(News.is_published == True, News.slug != slug)  # noqa: E712
        .order_by(News.published_at.desc())
        .limit(3)
        .all()
    )
    return render_template('news_detail.html', item=item, others=others)

@views.route('/jobs')
def jobs_page():
    vacancies = Vacancy.query.filter_by(is_active=True).order_by(Vacancy.sort_order, Vacancy.created_at.desc()).all()
    return render_template('jobs.html', vacancies=vacancies)

@views.route('/licenses')
def licenses_page():
    return render_template('licenses.html')

@views.route('/contact', methods=['GET', 'POST'])
def contact_page():
    form = ContactForm()
    if form.validate_on_submit():
        entry = ContactMessage(
            name=form.name.data.strip(),
            contact=form.contact.data.strip(),
            message=form.message.data.strip() if form.message.data else '',
        )
        db.session.add(entry)
        db.session.commit()
        current_app.logger.info(f"Новая заявка с сайта: {entry.name} ({entry.contact})")
        flash('Заявка отправлена. Мы свяжемся с вами в ближайшее время.', 'success')
        return redirect(url_for('views.contact_page'))
    return render_template('contact.html', form=form)
