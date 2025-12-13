from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user, login_required

def admin_required(f):
    @wraps(f)
    @login_required # Assicura che l'utente sia loggato prima di controllare il ruolo
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            flash('Non hai i permessi di amministratore per accedere a questa pagina.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

def manager_required(f):
    @wraps(f)
    @login_required # Assicura che l'utente sia loggato prima di controllare il ruolo
    def decorated_function(*args, **kwargs):
        if not current_user.roles.filter_by(nome_ruolo='Responsabile').first():
            flash('Non hai i permessi di responsabile per accedere a questa pagina.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function