import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from config import Config

# Inizializza le estensioni
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
# Imposta la rotta a cui reindirizzare per il login (il nome è 'blueprint.funzione')
login_manager.login_view = 'auth.login'
login_manager.login_message = "Per accedere a questa pagina è necessario effettuare il login."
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

    # Importa i modelli qui per il contesto dell'applicazione
    from app import models

    # Registra i blueprint
    from app.routes import main as main_blueprint
    app.register_blueprint(main_blueprint)

    from app.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')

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

    return app

@login_manager.user_loader
def load_user(user_id):
    """Questa funzione viene usata da Flask-Login per caricare un utente dato il suo ID."""
    from app.models import Utente
    return Utente.query.get(int(user_id))
