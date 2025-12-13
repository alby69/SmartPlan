from flask import render_template, flash, redirect, url_for, Blueprint, request, abort
from app import db
from app.forms import RuoloForm, UfficioForm, UtenteForm, EditUtenteForm, RichiestaSmartWorkingForm, GestioneRichiesteForm # Added new forms
from app.models import Ruolo, Ufficio, Utente, Richiesta # Added Richiesta model
from werkzeug.security import generate_password_hash
from app.decorators import admin_required, manager_required # Added manager_required
from flask_login import login_required, current_user # Added current_user
import json # To handle JSON field for giorni_settimana
from datetime import datetime, date, timedelta # Added for calendar views
import calendar # Added for calendar views

# Helper function to get smart working requests for a given date range
def get_smart_requests_for_period(start_date, end_date):
    """
    Fetches smart working requests that are active within the given date range.
    Returns a dictionary where keys are dates and values are lists of (user, request) tuples.
    """
    # Query all requests that overlap with the period
    # A request (start, end) overlaps with (period_start, period_end) if:
    # (start <= period_end) AND (end >= period_start)
    all_overlapping_requests = Richiesta.query.filter(
        Richiesta.data_inizio_periodo <= end_date,
        Richiesta.data_fine_periodo >= start_date
    ).all()

    requests_by_date = {}
    for single_date in (start_date + timedelta(n) for n in range((end_date - start_date).days + 1)):
        requests_by_date[single_date] = []

    for req in all_overlapping_requests:
        giorni_sw = json.loads(req.giorni_settimana) # Days of week for this request

        # Iterate through each day of the request's period
        current_req_date = req.data_inizio_periodo
        while current_req_date <= req.data_fine_periodo:
            if start_date <= current_req_date <= end_date: # Check if this day is within the period we care about
                # Check if the day of the week matches one of the smart working days
                day_of_week_str = ['Lunedì', 'Martedì', 'Mercoledì', 'Giovedì', 'Venerdì', 'Sabato', 'Domenica'][current_req_date.weekday()]
                if day_of_week_str in giorni_sw:
                    requests_by_date[current_req_date].append((req.utente, req))
            current_req_date += timedelta(days=1)
            
    return requests_by_date

# Creiamo un Blueprint per organizzare le rotte
main = Blueprint('main', __name__)

# --- CONFIGURAZIONE GENERICA DEI MODELLI ---
# Questo dizionario mappa i nomi dei modelli a tutte le informazioni necessarie
# per gestirli in modo generico.
MODEL_CONFIG = {
    'ruolo': {
        'model_class': Ruolo,
        'form_class': RuoloForm,
        'edit_form_class': RuoloForm, # RuoloForm è riusato per edit
        'title': 'Ruoli',
        'order_by': Ruolo.nome_ruolo,
        'list_columns': [
            ('id', '#'),
            ('nome_ruolo', 'Nome Ruolo'),
        ],
        'get_edit_form_init_kwargs': lambda item: {'original_nome_ruolo': item.nome_ruolo},
        'populate_edit_form': lambda form, item: setattr(form.nome_ruolo, 'data', item.nome_ruolo),
        'update_item': lambda item, form: setattr(item, 'nome_ruolo', form.nome_ruolo.data),
    },
    'ufficio': {
        'model_class': Ufficio,
        'form_class': UfficioForm,
        'edit_form_class': UfficioForm, # UfficioForm è riusato per edit
        'title': 'Uffici',
        'order_by': Ufficio.nome_ufficio,
        'list_columns': [
            ('id', '#'),
            ('nome_ufficio', 'Nome Ufficio'),
        ],
        'get_edit_form_init_kwargs': lambda item: {'original_nome_ufficio': item.nome_ufficio},
        'populate_edit_form': lambda form, item: setattr(form.nome_ufficio, 'data', item.nome_ufficio),
        'update_item': lambda item, form: setattr(item, 'nome_ufficio', form.nome_ufficio.data),
    },
    'utente': {
        'model_class': Utente,
        'form_class': UtenteForm,
        'edit_form_class': EditUtenteForm,
        'title': 'Utenti',
        'order_by': Utente.cognome,
        'list_columns': [
            ('id', '#'),
            ('cognome', 'Cognome'),
            ('nome', 'Nome'),
            ('email', 'Email'),
            ('ufficio', 'Ufficio'),
            ('roles', 'Ruoli'),
            ('responsabile', 'Responsabile'),
        ],
        'get_edit_form_init_kwargs': lambda item: {'original_email': item.email},
        'populate_edit_form': lambda form, item: (
            setattr(form.nome, 'data', item.nome),
            setattr(form.cognome, 'data', item.cognome),
            setattr(form.email, 'data', item.email),
            setattr(form.ufficio, 'data', item.ufficio),
            setattr(form.roles, 'data', item.roles.all()), # QuerySelectMultipleField expects a list of objects
            setattr(form.responsabile, 'data', item.responsabile)
        ),
        'update_item': lambda item, form: (
            setattr(item, 'nome', form.nome.data),
            setattr(item, 'cognome', form.cognome.data),
            setattr(item, 'email', form.email.data),
            setattr(item, 'ufficio', form.ufficio.data),
            setattr(item, 'roles', form.roles.data), # Update many-to-many relationship
            setattr(item, 'responsabile', form.responsabile.data),
            setattr(item, 'password_hash', generate_password_hash(form.password.data)) if form.password.data else None
        ),
    },
}

main_menu_items = [
    {
        'text': 'Richiedi Smart Working',
        'endpoint': 'main.richiesta_smart_working',
        'roles': [], # Visible to all authenticated users
    },
    {
        'text': 'Le Mie Richieste Smart',
        'endpoint': 'main.mie_richieste',
        'roles': [], # Visible to all authenticated users
    },
    {
        'text': 'Calendario Smart Working',
        'endpoint': 'main.smart_working_calendar', # Will create this route next
        'roles': [], # Visible to all authenticated users
    },
    {
        'text': 'Gestione Richieste Dipendenti',
        'endpoint': 'main.gestione_richieste_responsabile',
        'roles': ['Responsabile'],
    },
    {
        'text': 'Gestione Ruoli',
        'endpoint': 'main.gestione',
        'kwargs': {'model_name': 'ruolo'},
        'roles': ['Admin'],
    },
    {
        'text': 'Gestione Uffici',
        'endpoint': 'main.gestione',
        'kwargs': {'model_name': 'ufficio'},
        'roles': ['Admin'],
    },
    {
        'text': 'Gestione Utenti',
        'endpoint': 'main.gestione',
        'kwargs': {'model_name': 'utente'},
        'roles': ['Admin'],
    },
]

@main.route('/')
@main.route('/index')
def index():
    """Homepage dell'applicazione."""
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]
    
    # Create a copy to avoid modifying the global list
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy() # Create a shallow copy
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']: # No specific roles required
                is_visible = True
            else: # Check if user has any of the required roles
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break # Found a matching role, no need to check further for this item
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    return render_template('index.html', main_menu_items=menu_items_for_template, user_role_names=user_role_names)

@main.route('/richiesta_smart_working', methods=['GET', 'POST'])
@login_required
def richiesta_smart_working():
    """Permette all'utente di inviare una richiesta di smart working."""
    form = RichiestaSmartWorkingForm()
    if form.validate_on_submit():
        richiesta = Richiesta(
            id_utente=current_user.id,
            data_inizio_periodo=form.data_inizio_periodo.data,
            data_fine_periodo=form.data_fine_periodo.data,
            giorni_settimana=json.dumps(form.giorni_settimana.data), # Store as JSON string
            note_utente=form.note_utente.data,
            stato='Ricevuta' # Default status
        )
        db.session.add(richiesta)
        db.session.commit()
        flash('La tua richiesta di smart working è stata inviata con successo!', 'success')
        return redirect(url_for('main.mie_richieste'))
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]
    # Create a copy to avoid modifying the global list
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy() # Create a shallow copy
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']: # No specific roles required
                is_visible = True
            else: # Check if user has any of the required roles
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break # Found a matching role, no need to check further for this item
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    return render_template('richiesta_smart.html', title='Richiesta Smart Working', form=form, main_menu_items=menu_items_for_template, user_role_names=user_role_names)

@main.route('/mie_richieste')
@login_required
def mie_richieste():
    """Mostra all'utente le proprie richieste di smart working."""
    richieste = Richiesta.query.filter_by(id_utente=current_user.id).order_by(Richiesta.data_creazione.desc()).all()
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]

    # Create a copy to avoid modifying the global list
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy() # Create a shallow copy
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']: # No specific roles required
                is_visible = True
            else: # Check if user has any of the required roles
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break # Found a matching role, no need to check further for this item
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    return render_template('mie_richieste.html', title='Le Tue Richieste Smart Working', richieste=richieste, main_menu_items=menu_items_for_template, user_role_names=user_role_names)

@main.route('/smart_working_calendar')
@login_required
def smart_working_calendar():
    """Entry point for the smart working calendar, redirects to the current month's view."""
    now = datetime.now()
    return redirect(url_for('main.monthly_calendar', year=now.year, month=now.month))

@main.route('/calendar/monthly/<int:year>/<int:month>')
@login_required
def monthly_calendar(year, month):
    """Displays a monthly calendar view of smart working requests."""
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]
    
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy()
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']:
                is_visible = True
            else:
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    # Calculate month start and end dates
    first_day_of_month = date(year, month, 1)
    last_day_of_month = date(year, month, calendar.monthrange(year, month)[1])

    # Get smart working requests for the entire month
    smart_requests_data = get_smart_requests_for_period(first_day_of_month, last_day_of_month)

    # Prepare calendar grid
    cal = calendar.Calendar(firstweekday=calendar.MONDAY) # Start week on Monday
    month_days = cal.monthdayscalendar(year, month)

    calendar_grid = []
    for week in month_days:
        week_data = []
        for day in week:
            if day == 0: # Day belongs to previous or next month
                week_data.append({'day': None, 'requests': []})
            else:
                current_date = date(year, month, day)
                week_data.append({
                    'day': day,
                    'date': current_date,
                    'requests': smart_requests_data.get(current_date, [])
                })
        calendar_grid.append(week_data)

    # Navigation for previous/next month
    prev_month_date = first_day_of_month - timedelta(days=1)
    next_month_date = last_day_of_month + timedelta(days=1)

    return render_template(
        'calendar_monthly.html',
        title=f'Calendario Smart Working - {first_day_of_month.strftime("%B %Y")}',
        year=year,
        month=month,
        calendar_grid=calendar_grid,
        prev_month_year=prev_month_date.year,
        prev_month_month=prev_month_date.month,
        next_month_year=next_month_date.year,
        next_month_month=next_month_date.month,
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names, # Keep this for consistency, though not directly used in Jinja2 anymore for menu visibility
        smart_requests=smart_requests_data,
        now=datetime.now()
    )

@main.route('/calendar/weekly/<int:year>/<int:week_num>')
@login_required
def weekly_calendar(year, week_num):
    """Displays a weekly calendar view of smart working requests."""
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]
    
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy()
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']:
                is_visible = True
            else:
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    # Calculate week start and end dates
    # Week number is typically 1-indexed, ISO week starts on Monday
    # Find the first day of the year
    first_day_of_year = date(year, 1, 1)
    
    # Calculate the first Monday of the year (or the Monday of the first week)
    # ISO week 1 starts with the Monday of the week containing Jan 4th
    # Python's isocalendar().week is ISO week number
    
    # Find the date for the given ISO year and week number (Monday of that week)
    # datetime.isocalendar() returns (year, week, weekday)
    # To get the date from year and week, we can use an approximation and then adjust
    # This is a bit tricky, a simpler way is to find the date of the first day of the year
    # and then add days based on week_num and weekday
    
    # Simpler approach: construct date for Jan 4th of the given year
    # and then adjust to find the start of the week.
    # From Python 3.8, datetime.fromisocalendar(year, week, weekday) is available.
    # Assuming Python 3.8+ given previous errors related to recent WTForms changes.
    
    # Construct the Monday of the requested week
    start_of_week = date.fromisocalendar(year, week_num, 1) # 1 for Monday

    end_of_week = start_of_week + timedelta(days=6)

    # Get smart working requests for the entire week
    smart_requests_data = get_smart_requests_for_period(start_of_week, end_of_week)

    # Prepare calendar grid for the week
    week_days = []
    current_day = start_of_week
    while current_day <= end_of_week:
        week_days.append({
            'day': current_day.day,
            'date': current_day,
            'requests': smart_requests_data.get(current_day, [])
        })
        current_day += timedelta(days=1)

    # Navigation for previous/next week
    prev_week_date = start_of_week - timedelta(weeks=1)
    next_week_date = end_of_week + timedelta(days=1) # This will be the start of the next week

    # Need to handle year transitions for week number
    # prev_week_num = prev_week_date.isocalendar()[1]
    # prev_week_year = prev_week_date.isocalendar()[0]
    # next_week_num = next_week_date.isocalendar()[1]
    # next_week_year = next_week_date.isocalendar()[0]
    
    # A cleaner way for prev/next week:
    prev_week_year, prev_week_num, _ = prev_week_date.isocalendar()
    next_week_year, next_week_num, _ = (start_of_week + timedelta(weeks=1)).isocalendar() # Correctly get next week's ISO year and week number

    return render_template(
        'calendar_weekly.html',
        title=f'Calendario Smart Working - Settimana {week_num}, {year}',
        year=year,
        week_num=week_num,
        week_days=week_days,
        prev_week_year=prev_week_year,
        prev_week_num=prev_week_num,
        next_week_year=next_week_year,
        next_week_num=next_week_num,
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names, # Keep this for consistency
        now=datetime.now() # For highlighting current day
    )

@main.route('/gestione_richieste_responsabile', methods=['GET', 'POST']) # Added POST method
@login_required
@manager_required
def gestione_richieste_responsabile():
    """Permette al responsabile di visualizzare e gestire le richieste di smart working dei propri dipendenti."""
    gestione_form = GestioneRichiesteForm()

    # Ottieni i dipendenti del responsabile corrente
    # current_user.dipendenti è una relazione dinamica, quindi possiamo usarla per filtrare
    dipendenti = current_user.dipendenti.all()
    dipendenti_ids = [d.id for d in dipendenti]
    
    # Query per le richieste dei dipendenti del responsabile corrente
    richieste_query = Richiesta.query.filter(Richiesta.id_utente.in_(dipendenti_ids)).order_by(Richiesta.data_creazione.desc())

    if request.method == 'POST' and gestione_form.validate_on_submit():
        # L'obiettivo è aggiornare lo stato di una singola richiesta
        # Il form in questo esempio è generico, avremmo bisogno di un modo per identificare la richiesta da aggiornare
        # Questo può essere fatto passando l'ID della richiesta tramite un campo nascosto nel form o come parte dell'URL
        
        # Per ora, simuliamo l'aggiornamento di una richiesta specifica o di tutte le richieste in sospeso
        # Questa logica andrebbe raffinata per un sistema multi-richiesta
        richiesta_id_to_update = request.form.get('richiesta_id') # Assumiamo che l'ID sia passato
        if richiesta_id_to_update:
            richiesta = Richiesta.query.get(richiesta_id_to_update)
            if richiesta and richiesta.utente.responsabile == current_user: # Verifica che sia un dipendente diretto
                richiesta.stato = gestione_form.stato.data
                richiesta.note_responsabile = gestione_form.note_responsabile.data
                db.session.commit()
                flash(f'Stato richiesta {richiesta_id_to_update} aggiornato a {richiesta.stato}.', 'success')
            else:
                flash('Non autorizzato ad aggiornare questa richiesta.', 'danger')
        else:
            flash('ID richiesta non fornito per l\'aggiornamento.', 'danger')
        return redirect(url_for('main.gestione_richieste_responsabile'))

    richieste_dipendenti = richieste_query.all()

    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]

    # Create a copy to avoid modifying the global list
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy() # Create a shallow copy
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']: # No specific roles required
                is_visible = True
            else: # Check if user has any of the required roles
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break # Found a matching role, no need to check further for this item
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    return render_template('gestione_richieste_resp.html', 
                            title='Gestione Richieste Smart Working', 
                            richieste=richieste_dipendenti,
                            gestione_form=gestione_form,
                            main_menu_items=menu_items_for_template, user_role_names=user_role_names)


@main.route('/gestione/<string:model_name>', methods=['GET', 'POST'])
@login_required
@admin_required
def gestione(model_name):
    """Pagina generica per la gestione (visualizzazione e aggiunta) dei modelli."""
    if model_name not in MODEL_CONFIG:
        abort(404)
    
    config = MODEL_CONFIG[model_name]
    Model = config['model_class']
    Form = config['form_class']
    
    form = Form()
    if form.validate_on_submit():
        new_item_data = {}
        if model_name == 'utente':
            new_item_data['password_hash'] = generate_password_hash(form.password.data)
            new_item_data['ufficio'] = form.ufficio.data
            new_item_data['roles'] = form.roles.data
            new_item_data['responsabile'] = form.responsabile.data
            new_item_data['nome'] = form.nome.data
            new_item_data['cognome'] = form.cognome.data
            new_item_data['email'] = form.email.data
        else:
            # Per Ruolo/Ufficio, i campi corrispondono direttamente
            for field_name, _ in config['list_columns']:
                if hasattr(form, field_name) and field_name != 'id': # ID non è un campo del form
                    new_item_data[field_name] = getattr(form, field_name).data
        
        new_item = Model(**new_item_data)
        db.session.add(new_item)
        db.session.commit()
        flash(f'Nuovo {model_name.capitalize()} aggiunto con successo!', 'success')
        return redirect(url_for('main.gestione', model_name=model_name))
    
    lista_items = Model.query.order_by(config['order_by']).all()
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]

    # Create a copy to avoid modifying the global list
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy() # Create a shallow copy
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']: # No specific roles required
                is_visible = True
            else: # Check if user has any of the required roles
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break # Found a matching role, no need to check further for this item
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    return render_template(
        'gestione.html',
        title=f'Gestione {config["title"]}',
        model_name=model_name,
        form=form,
        lista=lista_items,
        list_columns=config['list_columns'],
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names
    )

@main.route('/modifica/<string:model_name>/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def modifica(model_name, id):
    """Pagina generica per modificare un record esistente."""
    if model_name not in MODEL_CONFIG:
        abort(404)

    config = MODEL_CONFIG[model_name]
    Model = config['model_class']
    EditForm = config['edit_form_class']
    
    item = Model.query.get_or_404(id)

    form_init_kwargs = config.get('get_edit_form_init_kwargs', lambda x: {})(item)
    form = EditForm(**form_init_kwargs)

    if form.validate_on_submit():
        config['update_item'](item, form)
        db.session.commit()
        flash(f'{model_name.capitalize()} aggiornato con successo!', 'success')
        return redirect(url_for('main.gestione', model_name=model_name))
    elif request.method == 'GET':
        config['populate_edit_form'](form, item)

    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]

    # Create a copy to avoid modifying the global list
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy() # Create a shallow copy
        is_visible = False
        if current_user.is_authenticated:
            if not item_copy['roles']: # No specific roles required
                is_visible = True
            else: # Check if user has any of the required roles
                for required_role_name in item_copy['roles']:
                    if required_role_name in user_role_names:
                        is_visible = True
                        break # Found a matching role, no need to check further for this item
        item_copy['is_visible'] = is_visible
        menu_items_for_template.append(item_copy)

    return render_template(
        'modifica.html',
        title=f'Modifica {model_name.capitalize()}',
        model_name=model_name,
        form=form,
        item=item, # Passa l'item per eventuali usi nel template (es. ID nel titolo)
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names
    )