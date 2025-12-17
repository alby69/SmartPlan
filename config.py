import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
# Carica le variabili d'ambiente da .env
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    """Configurazioni per l'applicazione Flask."""
    # Chiave segreta per la sicurezza delle sessioni
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'una-chiave-segreta-molto-difficile'
    
    # Configurazione del database SQLAlchemy
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'instance', 'app.db')
    
    # Disabilita una feature di SQLAlchemy non necessaria che consuma risorse
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Lingue supportate dall'applicazione
    LANGUAGES = ['it', 'en']

    # Imposta la locale predefinita per Flask-Babel
    BABEL_DEFAULT_LOCALE = 'it'
