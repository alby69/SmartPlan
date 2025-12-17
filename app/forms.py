from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, BooleanField, TextAreaField, SelectMultipleField, HiddenField
from wtforms.fields import DateField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, Optional
from wtforms_sqlalchemy.fields import QuerySelectField, QuerySelectMultipleField
from flask_babel import lazy_gettext as _l
from wtforms import widgets
from app.models import Ruolo, Ufficio, Utente, Richiesta # Import Richiesta model

# --- Login Form ---
class LoginForm(FlaskForm):
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
    password = PasswordField(_l('Password'), validators=[DataRequired()])
    remember_me = BooleanField(_l('Remember Me'))
    submit = SubmitField(_l('Login'))

# --- Form Query Factory ---
def uffici_query():
    return Ufficio.query

def ruoli_query():
    return Ruolo.query

def responsabili_query():
    return Utente.query.filter(Utente.roles.any(Ruolo.nome_ruolo.in_(['Responsabile', 'Admin'])))

# --- Management Forms ---
class RuoloForm(FlaskForm):
    """Form to add or edit a role."""
    nome_ruolo = StringField(_l('Role Name'), validators=[DataRequired()])
    submit = SubmitField(_l('Save'))

    def __init__(self, original_nome_ruolo=None, *args, **kwargs):
        super(RuoloForm, self).__init__(*args, **kwargs)
        self.original_nome_ruolo = original_nome_ruolo

    def validate_nome_ruolo(self, nome_ruolo):
        if nome_ruolo.data != self.original_nome_ruolo:
            ruolo = Ruolo.query.filter_by(nome_ruolo=nome_ruolo.data).first()
            if ruolo:
                raise ValidationError(_l('This role already exists.'))

class UfficioForm(FlaskForm):
    """Form to add or edit a department."""
    nome_ufficio = StringField(_l('Department Name'), validators=[DataRequired()])
    submit = SubmitField(_l('Save'))

    def __init__(self, original_nome_ufficio=None, *args, **kwargs):
        super(UfficioForm, self).__init__(*args, **kwargs)
        self.original_nome_ufficio = original_nome_ufficio

    def validate_nome_ufficio(self, nome_ufficio):
        if nome_ufficio.data != self.original_nome_ufficio:
            ufficio = Ufficio.query.filter_by(nome_ufficio=nome_ufficio.data).first()
            if ufficio:
                raise ValidationError(_l('This department already exists.'))

class UtenteForm(FlaskForm):
    """Form to add a new user."""
    nome = StringField(_l('First Name'), validators=[DataRequired()])
    cognome = StringField(_l('Last Name'), validators=[DataRequired()])
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
    password = PasswordField(_l('Password'), validators=[DataRequired()])
    password2 = PasswordField(_l('Confirm Password'), validators=[DataRequired(), EqualTo('password')])
    ufficio = QuerySelectField(_l('Department'), query_factory=uffici_query, get_label='nome_ufficio', allow_blank=False)
    roles = QuerySelectMultipleField(_l('Roles'), query_factory=ruoli_query, get_label='nome_ruolo', allow_blank=False)
    responsabile = QuerySelectField(_l('Manager'), query_factory=responsabili_query, get_label='cognome', allow_blank=True, get_pk=lambda obj: obj.id)
    submit = SubmitField(_l('Register User'))

    def validate_email(self, email):
        user = Utente.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError(_l('This email is already in use.'))

class EditUtenteForm(FlaskForm):
    """Form to edit an existing user."""
    nome = StringField(_l('First Name'), validators=[DataRequired()])
    cognome = StringField(_l('Last Name'), validators=[DataRequired()])
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
    password = PasswordField(_l('New Password'), validators=[Optional(), EqualTo('password2', message=_l('Passwords must match.'))])
    password2 = PasswordField(_l('Confirm New Password'), validators=[Optional()])
    ufficio = QuerySelectField(_l('Department'), query_factory=uffici_query, get_label='nome_ufficio', allow_blank=False)
    roles = QuerySelectMultipleField(_l('Roles'), query_factory=ruoli_query, get_label='nome_ruolo', allow_blank=False)
    responsabile = QuerySelectField(_l('Manager'), query_factory=responsabili_query, get_label='cognome', allow_blank=True, get_pk=lambda obj: obj.id)
    submit = SubmitField(_l('Save Changes'))

    def __init__(self, original_email, *args, **kwargs):
        super(EditUtenteForm, self).__init__(*args, **kwargs)
        self.original_email = original_email

    def validate_email(self, email):
        if email.data != self.original_email:
            user = Utente.query.filter_by(email=self.email.data).first()
            if user:
                raise ValidationError(_l('This email is already in use.'))

class RichiestaSmartWorkingForm(FlaskForm):
    """Form to submit a smart working request."""
    nome = StringField(_l('Request Name'), validators=[Optional()])
    data_inizio_periodo = DateField(_l('Start Date'), format='%Y-%m-%d', validators=[DataRequired()])
    data_fine_periodo = DateField(_l('End Date'), format='%Y-%m-%d', validators=[DataRequired()])
    
    giorni_settimana = SelectMultipleField(
        _l('Smart Working Days'),
        choices=[
            ('0', _l('Monday')),
            ('1', _l('Tuesday')),
            ('2', _l('Wednesday')),
            ('3', _l('Thursday')),
            ('4', _l('Friday'))
        ],
        option_widget=widgets.CheckboxInput(),
        widget=widgets.ListWidget(prefix_label=False),
        validators=[DataRequired(message='Select at least one day of the week.')]
    )
    
    note_utente = TextAreaField('Notes (optional)', validators=[Optional()])
    submit = SubmitField(_l('Submit Smart Working Request'))

    def validate_data_fine_periodo(self, field):
        if field.data < self.data_inizio_periodo.data:
            raise ValidationError(_l('The end date cannot be earlier than the start date.'))

class ModificaRichiestaForm(FlaskForm):
    """Form to modify an existing smart working request."""
    parent_id = HiddenField('Parent ID')
    nome = StringField(_l('Modification Name'), validators=[Optional()])
    data_inizio_periodo = DateField(_l('Start Date'), format='%Y-%m-%d', validators=[DataRequired()])
    data_fine_periodo = DateField(_l('End Date'), format='%Y-%m-%d', validators=[DataRequired()])
    
    giorni_settimana = SelectMultipleField(
        _l('Smart Working Days'),
        choices=[
            ('0', _l('Monday')),
            ('1', _l('Tuesday')),
            ('2', _l('Wednesday')),
            ('3', _l('Thursday')),
            ('4', _l('Friday'))
        ],
        option_widget=widgets.CheckboxInput(),
        widget=widgets.ListWidget(prefix_label=False),
        validators=[DataRequired(message=_l('Select at least one day of the week.'))]
    )
    
    note_utente = TextAreaField(_l('Notes (optional)'), validators=[Optional()])
    submit = SubmitField(_l('Save Modification'))

    def validate_data_fine_periodo(self, field):
        if field.data < self.data_inizio_periodo.data:
            raise ValidationError(_l('The end date cannot be earlier than the start date.'))


class GestioneRichiesteForm(FlaskForm):
    """Form for managing requests by the manager."""
    stato = SelectField(_l('Status'), choices=[
        ('Ricevuta', _l('Received')),
        ('Approvata', _l('Approved')),
        ('Rifiutata', _l('Rejected'))
    ], validators=[DataRequired()])
    note_responsabile = TextAreaField(_l('Manager Notes (optional)'), validators=[Optional()])
    submit = SubmitField(_l('Update Request Status'))

def utenti_query():
    return Utente.query

class CalendarFilterForm(FlaskForm):
    """Form to filter the smart working requests calendar."""
    ufficio = QuerySelectField(_l('Department'), query_factory=uffici_query, get_label='nome_ufficio', allow_blank=True, blank_text=_l('-- All Departments --'))
    stato = SelectField(_l('Status'), choices=[
        ('', '-- All Statuses --'),
        ('Approvata', 'Approved'),
        ('Ricevuta', 'Received'),
        ('Rifiutata', 'Rejected')
    ], validators=[Optional()])
    dipendente = QuerySelectField(_l('Employee'), query_factory=utenti_query, get_label=lambda u: f'{u.cognome} {u.nome}', allow_blank=True, blank_text=_l('-- All Employees --'))
    responsabile = QuerySelectField(_l('Manager'), query_factory=responsabili_query, get_label=lambda u: f'{u.cognome} {u.nome}', allow_blank=True, blank_text=_l('-- All Managers --'))
    submit = SubmitField(_l('Filter'))
    clear = SubmitField(_l('Clear Filters'))