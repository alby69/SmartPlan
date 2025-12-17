from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user, login_required
from flask_babel import _

def admin_required(f):
    @wraps(f)
    @login_required # Ensures the user is logged in before checking the role
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            flash(_('You do not have administrator permissions to access this page.'), 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

def manager_required(f):
    @wraps(f)
    @login_required # Ensures the user is logged in before checking the role
    def decorated_function(*args, **kwargs):
        if not current_user.roles.filter_by(nome_ruolo='Responsabile').first():
            flash(_('You do not have manager permissions to access this page.'), 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function