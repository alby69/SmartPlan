# SmartPlan

SmartPlan è un progetto web in Python/Flask per gestire la pianificazione e l'approvazione delle richieste di smart working per i dipendenti di un'azienda.

## Caratteristiche Principali
- **Gestione Utenti**: Sistema robusto con autenticazione (login/logout) e autorizzazione basata sui ruoli. Un utente può avere più ruoli (es. Dipendente e Responsabile).
- **Gestione Generica Entità**: Interfaccia unificata per la creazione, visualizzazione e modifica di Ruoli, Uffici e Utenti.
- **Flusso di Richieste Smart Working**: I dipendenti possono inviare richieste per periodi specifici di smart working.
- **Approvazione Richieste**: I responsabili hanno il compito di approvare o respingere le richieste dei loro dipendenti.
- **Visualizzazione Calendario**: Consulta un calendario mensile e settimanale per vedere i giorni di smart working di tutti i dipendenti.

---

## Struttura del Progetto

Il progetto segue un'architettura basata sul pattern "Application Factory" di Flask, che favorisce modularità, testabilità e scalabilità.

```
SmartPlan/
├── app/                      <-- Contiene il cuore dell'applicazione
│   ├── __init__.py           # Application Factory, inizializzazione di Flask e delle estensioni.
│   ├── models.py             # Definizione dei modelli del database (SQLAlchemy).
│   ├── forms.py              # Definizione dei form web (WTForms).
│   ├── routes.py             # Rotte principali e logica di gestione generica.
│   ├── auth.py               # Rotte e logica per l'autenticazione (login/logout).
│   ├── decorators.py         # Decoratori personalizzati (es. @admin_required).
│   ├── commands.py           # Comandi personalizzati per la CLI di Flask (es. popolamento DB).
│   └── templates/            # Contiene i template HTML (Jinja2).
│       ├── base.html         # Layout base dell'applicazione.
│       ├── index.html        # Pagina iniziale.
│       ├── _form_helper.html # Macro per il rendering generico dei campi form.
│       ├── gestione.html     # Template generico per listare e aggiungere entità.
│       ├── modifica.html     # Template generico per modificare entità.
│       ├── richiesta_smart.html # Form per le richieste di smart working.
│       ├── mie_richieste.html # Elenco delle richieste di smart working dell'utente.
│       ├── gestione_richieste_resp.html # Gestione richieste smart working per responsabili.
│       ├── calendar_monthly.html # Vista calendario mensile delle richieste smart working.
│       ├── calendar_weekly.html # Vista calendario settimanale delle richieste smart working.
│       └── auth/             # Template specifici per l'autenticazione.
│           └── login.html    # Pagina di login.
│
├── instance/                 <-- Cartella generata da Flask (non versionata)
│   └── app.db                # Database SQLite locale (se usato)
│
├── .venv/                    <-- Ambiente virtuale Python
│
├── app.py                    # Punto di ingresso principale per l'esecuzione dell'app.
├── config.py                 # File di configurazione (chiavi segrete, URL del database, ecc.).
├── requirements.txt          # Elenco delle dipendenze Python del progetto.
├── .env                      # Variabili d'ambiente (dati sensibili o configurazioni locali).
└── .gitignore                # File e cartelle ignorati dal controllo versione Git.
```

---

## Setup e Installazione

Per configurare e avviare il progetto in locale, segui questi passaggi:

**1. Clona il repository**
Se non l'hai già fatto, clona il repository e naviga nella sua directory:
```bash
git clone <URL_DEL_TUO_REPOSITORY>
cd SmartPlan
```

**2. Crea e attiva un ambiente virtuale**
È buona pratica isolare le dipendenze del progetto.
```bash
# Su macOS/Linux
python3 -m venv .venv
source .venv/bin/activate

# Su Windows
python -m venv .venv
.venv\Scripts\activate
```

**3. Installa le dipendenze**
Con l'ambiente virtuale attivo, installa tutte le librerie necessarie:
```bash
pip install -r requirements.txt
```

**4. Inizializza il Database**
Crea lo schema del database e popola con i dati iniziali.

```bash
# Imposta la variabile d'ambiente FLASK_APP
export FLASK_APP=app.py

# Elimina il database esistente (necessario per applicare le modifiche allo schema)
rm instance/app.db

# Avvia la shell di Flask e crea le tabelle
flask shell
```
Dentro la shell (`>>>`), digita:
```python
>>> db.create_all()
>>> exit()
```

**5. Crea un Utente Amministratore**
Utilizza il comando CLI personalizzato per creare il tuo primo utente con privilegi di amministratore. Questo comando creerà anche i ruoli e l'ufficio 'Admin'/'Amministrazione' se non esistono.
```bash
flask create-admin tua_email@example.com tua_password --nome "NomeAdmin" --cognome "CognomeAdmin"
```
Sostituisci `tua_email@example.com` e `tua_password` con le credenziali desiderate.

**6. Popola il Database con Dati di Esempio (Opzionale)**
Per testare l'applicazione con un set di dati più completo (ruoli, uffici, utenti di esempio), esegui:
```bash
flask populate-db
```

---

## Avvio dell'Applicazione

Con l'ambiente virtuale attivo e il database configurato, avvia il server di sviluppo:
```bash
flask run
```
L'applicazione sarà accessibile all'indirizzo `http://127.0.0.1:5000`.

---

## Utilizzo

1.  **Login**: Accedi all'applicazione tramite la pagina di login (`/auth/login`) utilizzando l'utente amministratore creato.
2.  **Gestione Entità**: Naviga nelle sezioni "Gestione Ruoli", "Gestione Uffici" e "Gestione Utenti" per visualizzare, aggiungere o modificare i record. Solo gli utenti con ruolo 'Admin' possono accedere a queste sezioni.
3.  **Visualizzazione Calendario**: Dopo il login, puoi accedere al "Calendario Smart Working" dal menu di navigazione per visualizzare le richieste di smart working di tutti i dipendenti in una vista mensile o settimanale.

---

## Modello Dati (SQLAlchemy)

Il database è strutturato sui seguenti modelli, con relazioni aggiornate:

-   `Ruolo`: Definisce i ruoli utente (es. 'Admin', 'Dipendente', 'Responsabile'). Relazione molti-a-molti con `Utente`.
-   `Ufficio`: Definisce gli uffici aziendali (es. 'Marketing', 'IT').
-   `Utente`: Anagrafica degli utenti, estende `UserMixin` per `Flask-Login`. Include credenziali, ufficio, e una lista di `Ruoli` (molti-a-molti). Ogni utente può avere un `Responsabile` (relazione ricorsiva).
-   `Richiesta`: Traccia le richieste di smart working, il loro stato ('Ricevuta', 'Approvata', 'Respinta') e il periodo di validità.

---