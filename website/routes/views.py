from flask import (
    Blueprint, current_app, logging, render_template, redirect, flash
)

views = Blueprint('views', __name__)

@views.route('/')
def begin_page():
    return render_template('begin.html')