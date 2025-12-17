import random
from flask import render_template, flash, redirect, url_for, Blueprint, request, abort, session, current_app
from app import db
from app.forms import RuoloForm, UfficioForm, UtenteForm, EditUtenteForm, RichiestaSmartWorkingForm, GestioneRichiesteForm, CalendarFilterForm, ModificaRichiestaForm
from app.models import Ruolo, Ufficio, Utente, Richiesta # Added Richiesta model
from werkzeug.security import generate_password_hash
from app.decorators import admin_required, manager_required # Added manager_required
from flask_login import login_required, current_user # Added current_user
from flask_babel import _, get_locale, format_date
import json
from datetime import datetime, date, timedelta # Added for calendar views
import calendar # Added for calendar views
from urllib.parse import urlparse, urlunparse
from sqlalchemy import or_
from sqlalchemy.orm import selectinload

# Helper function to get smart working requests for a given date range
def get_smart_requests_for_period(start_date, end_date, query=None):
    """
    Fetches smart working requests that are active within the given date range,
    handling parent-child override logic correctly.
    """
    if query is None:
        query = Richiesta.query

    # Eagerly load modifications to avoid N+1 queries.
    # We only need to query for base requests that overlap with the period.
    base_requests_query = query.options(selectinload(Richiesta.modifiche)).filter(
        Richiesta.parent_id.is_(None),
        Richiesta.data_inizio_periodo <= end_date,
        Richiesta.data_fine_periodo >= start_date
    )
    
    all_base_requests = base_requests_query.all()

    requests_by_date = {}
    for i in range((end_date - start_date).days + 1):
        day = start_date + timedelta(days=i)
        requests_by_date[day] = []

    # Create a map of users to their requests for efficient lookup
    user_req_map = {}
    for req in all_base_requests:
        if req.id_utente not in user_req_map:
            user_req_map[req.id_utente] = []
        user_req_map[req.id_utente].append(req)

    for user_id, requests in user_req_map.items():
        for day in requests_by_date:
            effective_req = None

            # Find the base request active for this day
            active_base_req = None
            for req in requests:
                if req.data_inizio_periodo <= day <= req.data_fine_periodo:
                    active_base_req = req
                    break # Assume only one base request can be active
            
            if not active_base_req:
                continue

            effective_req = active_base_req
            
            # Check for an overriding modification
            for mod in active_base_req.modifiche:
                if mod.data_inizio_periodo <= day <= mod.data_fine_periodo:
                    effective_req = mod
                    break # Found the override

            # Check if the user is in smart working according to the effective request
            giorni_sw_numerici = json.loads(effective_req.giorni_settimana) # Contiene stringhe come ['0', '2']
            if str(day.weekday()) in giorni_sw_numerici:
                requests_by_date[day].append((effective_req.utente, effective_req))

    return requests_by_date

# We create a Blueprint to organize routes
main = Blueprint('main', __name__)

def _prepare_menu_items(lang_code):
    """Helper function to prepare menu items for templates."""
    main_menu_items = current_app.config.get('MAIN_MENU_ITEMS', [])
    user_role_names = []
    if current_user.is_authenticated:
        user_role_names = [role.nome_ruolo for role in current_user.roles]
    
    menu_items_for_template = []
    for item in main_menu_items:
        item_copy = item.copy()
        item_copy['text'] = str(item['text'])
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
        
        kwargs = item_copy.get('kwargs', {})
        try:
            url = url_for(item_copy['endpoint'], lang_code=lang_code, **kwargs)
            item_copy['url'] = f"{url}?v={random.randint(1, 100000)}"
        except Exception:
            item_copy['url'] = '#'
            
        menu_items_for_template.append(item_copy)
    return menu_items_for_template, user_role_names

def get_model_config():
    """
    Returns the configuration dictionary for generic models.
    This is a function to ensure that the `_()` calls for translation
    are executed within a request context.
    """
    MODEL_CONFIG = {
        'ruolo': {
            'model_class': Ruolo,
            'form_class': RuoloForm,
            'edit_form_class': RuoloForm, # RuoloForm is reused for edit
            'title': _('Roles'),
            'order_by': Ruolo.nome_ruolo,
            'list_columns': [
                ('id', '#'),
                ('nome_ruolo', _('Role Name')),
            ],
            'get_edit_form_init_kwargs': lambda item: {'original_nome_ruolo': item.nome_ruolo},
            'populate_edit_form': lambda form, item: setattr(form.nome_ruolo, 'data', item.nome_ruolo),
            'update_item': lambda item, form: setattr(item, 'nome_ruolo', form.nome_ruolo.data),
        },
        'ufficio': {
            'model_class': Ufficio,
            'form_class': UfficioForm,
            'edit_form_class': UfficioForm, # UfficioForm è riusato per edit
            'title': _('Departments'),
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
            'title': _('Users'),
            'order_by': Utente.cognome,
            'list_columns': [
                ('id', '#'),
                ('cognome', _('Last Name')),
                ('nome', _('First Name')),
                ('email', _('Email')),
                ('ufficio', _('Department')),
                ('roles', _('Roles')),
                ('responsabile', _('Manager')),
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
    return MODEL_CONFIG

@main.route('/') # Questa rotta ora gestirà /<lang_code>/
def root(lang_code):
    # Reindirizza alla pagina index con il codice lingua corretto.
    return redirect(url_for('main.index', lang_code=lang_code))


@main.route('/index') # Questa rotta ora gestirà /<lang_code>/index
def index(lang_code):
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)
    return render_template('index.html', main_menu_items=menu_items_for_template, user_role_names=user_role_names)

@main.route('/richiesta_smart_working', methods=['GET', 'POST'])
@login_required
def richiesta_smart_working(lang_code):
    """Allows the user to submit a smart working request."""
    form = RichiestaSmartWorkingForm()
    if form.validate_on_submit():
        richiesta = Richiesta(
            id_utente=current_user.id,
            nome=form.nome.data,
            data_inizio_periodo=form.data_inizio_periodo.data,
            data_fine_periodo=form.data_fine_periodo.data,
            giorni_settimana=json.dumps(form.giorni_settimana.data), # Store as JSON string
            note_utente=form.note_utente.data,
            stato='Ricevuta' # Default status
        )
        db.session.add(richiesta)
        db.session.commit()
        flash(_('Your smart working request has been successfully submitted!'), 'success')
        return redirect(url_for('main.mie_richieste', lang_code=lang_code))

    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)
    return render_template('richiesta_smart.html', title=_('Smart Working Request'), form=form, main_menu_items=menu_items_for_template, user_role_names=user_role_names)

@main.route('/mie_richieste')
@login_required
def mie_richieste(lang_code):
    """Shows the user their smart working requests."""
    richieste = Richiesta.query.filter_by(id_utente=current_user.id, parent_id=None).order_by(Richiesta.data_creazione.desc()).all()
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)
    return render_template('mie_richieste.html', title=_('Your Smart Working Requests'), richieste=richieste, main_menu_items=menu_items_for_template, user_role_names=user_role_names)

@main.route('/smart_working_calendar')
@login_required
def smart_working_calendar(lang_code):
    """Entry point for the smart working calendar, redirects to the current month's view."""
    now = datetime.now()
    return redirect(url_for('main.monthly_calendar', lang_code=lang_code, year=now.year, month=now.month))

@main.route('/calendar/monthly/<int:year>/<int:month>', methods=['GET', 'POST'])
@login_required
def monthly_calendar(lang_code, year, month):
    """Displays a monthly calendar view of smart working requests."""
    form = CalendarFilterForm(request.form)
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)
    
    # Base query for requests
    base_query = Richiesta.query

    # --- Permissions Logic ---
    if 'Admin' in user_role_names:
        # Admin can see all requests
        pass
    elif 'Responsabile' in user_role_names:
        # Manager can see their own requests and their employees' requests
        dipendenti_ids = [d.id for d in current_user.dipendenti.all()]
        base_query = base_query.filter(or_(
            Richiesta.id_utente == current_user.id,
            Richiesta.id_utente.in_(dipendenti_ids)
        ))
    else:
        # Employee can see their own requests (any status) and others' approved requests
        base_query = base_query.filter(or_(
            Richiesta.id_utente == current_user.id,
            Richiesta.stato == 'Approvata'
        ))

    # --- Filtering Logic ---
    if form.validate_on_submit() and form.submit.data:
        query_needs_user_join = False
        if form.ufficio.data or form.responsabile.data:
            query_needs_user_join = True

        if query_needs_user_join:
            base_query = base_query.join(Richiesta.utente)

        if form.ufficio.data:
            base_query = base_query.filter(Utente.id_ufficio == form.ufficio.data.id)
        if form.stato.data:
            base_query = base_query.filter(Richiesta.stato == form.stato.data)
        if form.dipendente.data:
            base_query = base_query.filter(Richiesta.id_utente == form.dipendente.data.id)
        if form.responsabile.data:
            base_query = base_query.filter(Utente.id_responsabile == form.responsabile.data.id)
    
    if request.form.get('clear'):
        # Redirect to clear the form and filters
        return redirect(url_for('main.monthly_calendar', lang_code=lang_code, year=year, month=month))
        
    # Calculate month start and end dates
    first_day_of_month = date(year, month, 1)
    last_day_of_month = date(year, month, calendar.monthrange(year, month)[1])

    # Get smart working requests for the entire month using the filtered query
    smart_requests_data = get_smart_requests_for_period(first_day_of_month, last_day_of_month, query=base_query)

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
        title=_('Smart Working Calendar - %(month_year)s', month_year=format_date(first_day_of_month, 'MMMM yyyy')),
        year=year,
        month=month,
        form=form,
        calendar_grid=calendar_grid,
        prev_month_year=prev_month_date.year,
        prev_month_month=prev_month_date.month,
        next_month_year=next_month_date.year,
        next_month_month=next_month_date.month,
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names,
        now=datetime.now() 
    )

@main.route('/calendar/weekly/<int:year>/<int:week_num>')
@login_required
def weekly_calendar(lang_code, year, week_num):
    """Displays a weekly calendar view of smart working requests."""
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)

    # Calculate week start and end dates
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
    prev_week_year, prev_week_num, _ = prev_week_date.isocalendar()
    next_week_year, next_week_num, _ = (start_of_week + timedelta(weeks=1)).isocalendar()

    return render_template(
        'calendar_weekly.html',
        title=_('Smart Working Calendar - Week %(week_num)s, %(year)s', week_num=week_num, year=year),
        year=year,
        week_num=week_num,
        week_days=week_days,
        prev_week_year=prev_week_year,
        prev_week_num=prev_week_num,
        next_week_year=next_week_year,
        next_week_num=next_week_num,
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names,
        now=datetime.now() 
    )

@main.route('/gestione_richieste_responsabile', methods=['GET', 'POST']) # Added POST method
@login_required
@manager_required
def gestione_richieste_responsabile(lang_code):
    """Allows the manager to view and manage their employees' smart working requests."""
    gestione_form = GestioneRichiesteForm()

    # Get the current manager's employees
    dipendenti = current_user.dipendenti.all()
    dipendenti_ids = [d.id for d in dipendenti]
    
    # Query for the current manager's employees' requests
    richieste_query = Richiesta.query.filter(Richiesta.id_utente.in_(dipendenti_ids)).order_by(Richiesta.data_creazione.desc())

    if request.method == 'POST' and gestione_form.validate_on_submit():
        richiesta_id_to_update = request.form.get('richiesta_id') # Assume the ID is passed
        if richiesta_id_to_update:
            richiesta = Richiesta.query.get(richiesta_id_to_update)
            if richiesta and richiesta.utente.responsabile == current_user: # Verify it's a direct employee
                richiesta.stato = gestione_form.stato.data
                richiesta.note_responsabile = gestione_form.note_responsabile.data
                db.session.commit()
                flash(_('Request %(request_id)s status updated to %(status)s.', request_id=richiesta_id_to_update, status=richiesta.stato), 'success')
            else:
                flash(_('Unauthorized to update this request.'), 'danger')
        else:
            flash(_('Request ID not provided for update.'), 'danger')
        return redirect(url_for('main.gestione_richieste_responsabile', lang_code=lang_code))

    richieste_dipendenti = richieste_query.all()
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)

    return render_template('gestione_richieste_resp.html', 
                            title=_('Manage Smart Working Requests'),
                            richieste=richieste_dipendenti,
                            gestione_form=gestione_form,
                            main_menu_items=menu_items_for_template, user_role_names=user_role_names)


@main.route('/gestione/<string:model_name>', methods=['GET', 'POST'])
@login_required
@admin_required
def gestione(lang_code, model_name):
    MODEL_CONFIG = get_model_config()
    """Generic page for managing (viewing and adding) models."""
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
            # For Role/Department, fields correspond directly
            for field_name, __ in config['list_columns']:
                if hasattr(form, field_name) and field_name != 'id': # ID is not a form field
                    new_item_data[field_name] = getattr(form, field_name).data
        
        new_item = Model(**new_item_data)
        db.session.add(new_item)
        db.session.commit()
        flash(_('New %(model_name)s added successfully!', model_name=model_name.capitalize()), 'success')
        return redirect(url_for('main.gestione', lang_code=lang_code, model_name=model_name))
    
    lista_items = Model.query.order_by(config['order_by']).all()
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)

    return render_template(
        'gestione.html',
        title=_('Manage %(title)s', title=config["title"]),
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
def modifica(lang_code, model_name, id):
    MODEL_CONFIG = get_model_config()
    """Generic page for modifying an existing record."""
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
        flash(_('%(model_name)s updated successfully!', model_name=model_name.capitalize()), 'success')
        return redirect(url_for('main.gestione', lang_code=lang_code, model_name=model_name))
    elif request.method == 'GET':
        config['populate_edit_form'](form, item)

    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)

    return render_template(
        'modifica.html',
        title=_('Edit %(model_name)s', model_name=model_name.capitalize()),
        model_name=model_name,
        form=form,
        item=item, # Pass the item for any uses in the template (e.g., ID in the title)
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names
    )

@main.route('/richiesta/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_richiesta(lang_code, id):
    """Allows an admin to delete a request."""
    richiesta = Richiesta.query.get_or_404(id)
    db.session.delete(richiesta)
    db.session.commit()
    flash(_('The request has been successfully deleted.'), 'success')
    return redirect(url_for('main.mie_richieste', lang_code=lang_code))

@main.route('/richiesta/modifica/<int:id>', methods=['GET', 'POST'])
@login_required
def modifica_richiesta(lang_code, id):
    """Allows the user to modify their own smart working request."""
    parent_richiesta = Richiesta.query.get_or_404(id)

    # Security check: users can only modify their own requests, and not a modification itself
    if parent_richiesta.id_utente != current_user.id or parent_richiesta.parent_id is not None:
        abort(403)

    form = ModificaRichiestaForm()

    if form.validate_on_submit():
        modifica = Richiesta(
            id_utente=current_user.id,
            parent_id=parent_richiesta.id,
            nome=form.nome.data or f"Modification to '{parent_richiesta.nome}'",
            data_inizio_periodo=form.data_inizio_periodo.data,
            data_fine_periodo=form.data_fine_periodo.data,
            giorni_settimana=json.dumps(form.giorni_settimana.data),
            note_utente=form.note_utente.data,
            stato='Ricevuta'
        )
        db.session.add(modifica)
        db.session.commit()
        flash(_('Your modification request has been successfully submitted!'), 'success')
        return redirect(url_for('main.mie_richieste', lang_code=lang_code))
    elif request.method == 'GET':
        form.nome.data = f"Modification to '{parent_richiesta.nome}'"
        form.parent_id.data = parent_richiesta.id
    
    menu_items_for_template, user_role_names = _prepare_menu_items(lang_code)

    return render_template(
        'modifica_richiesta.html',
        title=_('Create Request Modification'),
        form=form,
        parent_richiesta=parent_richiesta,
        main_menu_items=menu_items_for_template,
        user_role_names=user_role_names
    )

@main.route('/language/<language>')
def set_language(lang_code, language=None):
    # Get the URL of the page the user came from
    referrer_url = request.referrer
    
    # If there's a referrer and it's an internal URL, try to redirect back to it with the new language.
    if referrer_url and urlparse(referrer_url).netloc == request.host:
        parsed_url = urlparse(referrer_url)
        path_parts = parsed_url.path.split('/')
        
        # Check if the path already has a language code prefix
        if len(path_parts) > 1 and path_parts[1] in current_app.config['LANGUAGES']:
            path_parts[1] = language # Replace the old language code
            new_path = '/'.join(path_parts)
            
            # Reconstruct the URL with the new path, keeping query parameters etc.
            new_referrer_url = urlunparse(parsed_url._replace(path=new_path))
            return redirect(new_referrer_url)
        else:
            # If referrer doesn't have a lang_code prefix, redirect to homepage with new lang
            return redirect(url_for('main.index', lang_code=language))
    
    # Fallback: if no referrer or not an internal URL, redirect to the homepage of the new language
    return redirect(url_for('main.index', lang_code=language))