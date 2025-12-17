from flask import render_template, redirect, url_for, flash, request, Blueprint, current_app, g
from flask_login import login_user, logout_user, current_user 
from app import db
from app.forms import LoginForm
from flask_babel import _
from app.models import Utente

# Creazione del Blueprint per l'autenticazione
auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login(lang_code):
    main_menu_items = current_app.config.get('MAIN_MENU_ITEMS', [])
    # Se l'utente è già loggato, lo reindirizzo alla homepage
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        # Cerco l'utente nel database tramite email
        user = Utente.query.filter_by(email=form.email.data).first()
        
        # Se l'utente non esiste o la password è errata, mostro un errore
        if user is None or not user.check_password(form.password.data):
            flash(_('Invalid credentials. Please try again.'), 'danger')
            return redirect(url_for('auth.login'))
        
        # Se le credenziali sono corrette, effettuo il login
        login_user(user, remember=form.remember_me.data)
        flash(_('Login successful!'), 'success')
        
        # Reindirizzo alla pagina successiva richiesta o alla index
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('main.index', lang_code=g.lang_code)
        return redirect(next_page)

    # Logica per visualizzare correttamente il menu anche per utenti non autenticati
    user_role_names = [] # L'utente non è autenticato, quindi non ha ruoli
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy()
        # Forza la traduzione della lazy string prima di passarla al template.
        item_copy['text'] = str(item['text'])
        # Per un utente non autenticato, nessun item che richiede un ruolo è visibile
        item_copy['is_visible'] = False
        menu_items_for_template.append(item_copy)

    return render_template(
        'auth/login.html',
        title=_('Login'),
        form=form,
        # Passa le variabili necessarie al template base per il rendering del menu
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names
    )


@auth.route('/logout')
def logout(lang_code):
    logout_user()
    return redirect(url_for('main.index', lang_code=g.lang_code))
