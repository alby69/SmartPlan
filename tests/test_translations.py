# tests/test_translations.py
import pytest
from app import create_app

@pytest.fixture
def app():
    """Crea e configura una nuova istanza dell'app per ogni test."""
    # Usa una configurazione di test se ne hai una
    app = create_app()
    app.config.update({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False, # Disabilita CSRF per i test dei form
    })
    yield app

@pytest.fixture
def client(app):
    """Un client di test per l'app."""
    return app.test_client()

def test_login_page_translation_it(client):
    """Verifica che la pagina di login sia corretta in italiano."""
    # Accedi alla pagina di login con il prefisso della lingua
    response = client.get('/it/auth/login')
    assert response.status_code == 200
    
    # pytest usa 'assert' per le verifiche.
    # Controlliamo che il testo sia presente nel corpo della risposta.
    # Usiamo `get_data(as_text=True)` per ottenere l'HTML come stringa.
    html = response.get_data(as_text=True)
    
    # Esempio: supponendo che tu abbia tradotto 'Login' in 'Accedi' nel file .po
    # assert '<h1>Accedi</h1>' in html # Controlla il titolo
    # assert 'value="Accedi"' in html # Controlla il pulsante di submit
    
    # Se non hai tradotto 'Login', il test verificherà la stringa originale
    assert 'Login' in html
    assert 'Remember Me' in html # In attesa della traduzione, verifica la stringa originale

def test_login_page_translation_en(client):
    """Verifica che la pagina di login sia corretta in inglese."""
    response = client.get('/en/auth/login')
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    
    # In inglese, ci aspettiamo le stringhe originali
    assert 'Login' in html
    assert 'Remember Me' in html
