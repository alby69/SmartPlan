from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user
from app import db
from app.auth import bp as auth
from app.forms import LoginForm
from app.models import Utente

@auth.route('/login', methods=['GET', 'POST'])
def login(lang_code):
    # Se l'utente è già loggato, lo reindirizzo alla homepage
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        # Cerco l'utente nel database tramite email
        user = Utente.query.filter_by(email=form.email.data).first()
        
        # Se l'utente non esiste o la password è errata, mostro un errore
        if user is None or not user.check_password(form.password.data):
            flash('Credenziali non valide. Riprova.', 'danger')
            return redirect(url_for('auth.login', lang_code=lang_code))
        
        # Se le credenziali sono corrette, effettuo il login
        login_user(user, remember=form.remember_me.data)
        flash('Login effettuato con successo!', 'success')
        
        # Reindirizzo alla pagina successiva richiesta o alla index
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('main.index', lang_code=lang_code)
        return redirect(next_page)
        
    return render_template('auth/login.html', title='Login', form=form)

@auth.route('/logout')
def logout(lang_code):
    logout_user()
    flash('Sei stato disconnesso.', 'info')
    return redirect(url_for('main.index', lang_code=lang_code))
