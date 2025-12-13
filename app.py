from app import create_app, db
from app.models import Utente, Ruolo, Ufficio, Richiesta

# Crea l'applicazione usando la factory
app = create_app()

@app.shell_context_processor
def make_shell_context():
    """
    Configura il contesto della shell di Flask.
    Permette di accedere a questi oggetti con il comando `flask shell`
    senza doverli importare manualmente.
    """
    return {
        'db': db,
        'Utente': Utente,
        'Ruolo': Ruolo,
        'Ufficio': Ufficio,
        'Richiesta': Richiesta
    }

if __name__ == '__main__':
    # Avvia l'applicazione in modalità debug.
    # Non usare in produzione!
    app.run(debug=True)
