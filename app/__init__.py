import os
from flask import Flask, request, session, g, redirect, url_for, current_app
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
import flask_babel
from config import Config

# Inizializza le estensioni
db = SQLAlchemy()
migrate = Migrate()
babel = flask_babel.Babel()
login_manager = LoginManager()
# Imposta la rotta a cui reindirizzare per il login (il nome è 'blueprint.funzione')

# Define main_menu_items here, using lazy_gettext for translations
main_menu_items = [
    {
        'text': flask_babel.lazy_gettext('Request Smart Working'),
        'endpoint': 'main.richiesta_smart_working',
        'roles': [], # Visible to all authenticated users
    },
    {
        'text': flask_babel.lazy_gettext('My Smart Requests'),
        'endpoint': 'main.mie_richieste',
        'roles': [], # Visible to all authenticated users
    },
    {
        'text': flask_babel.lazy_gettext('Smart Working Calendar'),
        'endpoint': 'main.smart_working_calendar', # Will create this route next
        'roles': [], # Visible to all authenticated users
    },
    {
        'text': flask_babel.lazy_gettext('Manage Employee Requests'),
        'endpoint': 'main.gestione_richieste_responsabile',
        'roles': ['Responsabile'],
    },
    {
        'text': flask_babel.lazy_gettext('Manage Roles'),
        'endpoint': 'main.gestione',
        'kwargs': {'model_name': 'ruolo'},
        'roles': ['Admin'],
    },
    {
        'text': flask_babel.lazy_gettext('Manage Departments'),
        'endpoint': 'main.gestione',
        'kwargs': {'model_name': 'ufficio'},
        'roles': ['Admin'],
    },
    {
        'text': flask_babel.lazy_gettext('Manage Users'),
        'endpoint': 'main.gestione',
        'kwargs': {'model_name': 'utente'},
        'roles': ['Admin'],
    },
]

login_manager.login_view = 'auth.login'
login_manager.login_message = flask_babel.lazy_gettext("Per accedere a questa pagina è necessario effettuare il login.")
login_manager.login_message_category = "warning"

def create_app(config_class=Config):
    """
    Crea e configura un'istanza dell'applicazione Flask.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Assicura che la cartella 'instance' esista
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Inizializza le estensioni con l'app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    babel.init_app(app)

    app.config['MAIN_MENU_ITEMS'] = main_menu_items

    # Registra il selettore della lingua assegnandolo direttamente.
    babel.localeselector_func = lambda: g.lang_code
    
    # Aggiunge esplicitamente get_locale al contesto dei template Jinja.
    app.jinja_env.globals['get_locale'] = flask_babel.get_locale

    # Registra i blueprint
    from app.routes import main as main_blueprint
    @main_blueprint.before_request
    def set_g_lang_code():
        lang_code_from_url = request.view_args.get('lang_code') if request.view_args else None
        print(f"DEBUG: Before request (main): request.view_args={request.view_args}, lang_code_from_url={lang_code_from_url}")
        if lang_code_from_url:
            g.lang_code = lang_code_from_url
        elif 'lang_code' in session:
            g.lang_code = session['lang_code']
        else:
            g.lang_code = request.accept_languages.best_match(app.config['LANGUAGES'])
        session['lang_code'] = g.lang_code # Persist selection
        print(f"DEBUG: Before request (main) END: g.lang_code={g.lang_code}, session['lang_code']={session['lang_code']}")

    app.register_blueprint(main_blueprint, url_prefix='/<lang_code>')

    from app.auth import auth as auth_blueprint
    @auth_blueprint.before_request
    def set_g_lang_code_auth():
        lang_code_from_url = request.view_args.get('lang_code') if request.view_args else None
        if lang_code_from_url:
            g.lang_code = lang_code_from_url
        elif 'lang_code' in session:
            g.lang_code = session['lang_code']
        else:
            g.lang_code = request.accept_languages.best_match(app.config['LANGUAGES'])
        session['lang_code'] = g.lang_code # Persist selection

    app.register_blueprint(auth_blueprint, url_prefix='/<lang_code>/auth')

    # ... (Keep existing custom Jinja2 filters, commands, and user_loader) ...


    # Custom Jinja2 filters
    import json
    @app.template_filter('fromjson')
    def from_json_filter(value):
        if value:
            return json.loads(value)
        return []


    # Registra i comandi CLI personalizzati
    from app.commands import create_admin, populate_db
    app.cli.add_command(create_admin)
    app.cli.add_command(populate_db)
    # I comandi di Babel verranno eseguiti tramite pybabel direttamente.

    @app.route('/')
    def index_redirect():
        # Determina la lingua preferita dal browser dell'utente.
        lang_code = request.accept_languages.best_match(app.config['LANGUAGES'])
        # Reindirizza alla homepage localizzata.
        return redirect(url_for('main.index', lang_code=lang_code))

    @login_manager.user_loader
    def load_user(user_id):
        """Questa funzione viene usata da Flask-Login per caricare un utente dato il suo ID."""
        from app.models import Utente
        return Utente.query.get(int(user_id))

    return app
