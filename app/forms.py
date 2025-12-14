from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, BooleanField, TextAreaField, SelectMultipleField, HiddenField
from wtforms.fields import DateField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, Optional
from wtforms_sqlalchemy.fields import QuerySelectField, QuerySelectMultipleField
from wtforms import widgets
from app.models import Ruolo, Ufficio, Utente, Richiesta # Import Richiesta model

# --- Form per il Login ---
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Ricordami')
    submit = SubmitField('Login')

# --- Factory per Query dei Form ---
def uffici_query():
    return Ufficio.query

def ruoli_query():
    return Ruolo.query

def responsabili_query():
    return Utente.query.filter(Utente.roles.any(Ruolo.nome_ruolo.in_(['Responsabile', 'Admin'])))

# --- Form di Gestione ---
class RuoloForm(FlaskForm):
    """Form per aggiungere o modificare un ruolo."""
    nome_ruolo = StringField('Nome Ruolo', validators=[DataRequired()])
    submit = SubmitField('Salva')

    def __init__(self, original_nome_ruolo=None, *args, **kwargs):
        super(RuoloForm, self).__init__(*args, **kwargs)
        self.original_nome_ruolo = original_nome_ruolo

    def validate_nome_ruolo(self, nome_ruolo):
        if nome_ruolo.data != self.original_nome_ruolo:
            ruolo = Ruolo.query.filter_by(nome_ruolo=nome_ruolo.data).first()
            if ruolo:
                raise ValidationError('Questo ruolo esiste già.')

class UfficioForm(FlaskForm):
    """Form per aggiungere o modificare un ufficio."""
    nome_ufficio = StringField('Nome Ufficio', validators=[DataRequired()])
    submit = SubmitField('Salva')

    def __init__(self, original_nome_ufficio=None, *args, **kwargs):
        super(UfficioForm, self).__init__(*args, **kwargs)
        self.original_nome_ufficio = original_nome_ufficio

    def validate_nome_ufficio(self, nome_ufficio):
        if nome_ufficio.data != self.original_nome_ufficio:
            ufficio = Ufficio.query.filter_by(nome_ufficio=nome_ufficio.data).first()
            if ufficio:
                raise ValidationError('Questo ufficio esiste già.')

class UtenteForm(FlaskForm):
    """Form per aggiungere un nuovo utente."""
    nome = StringField('Nome', validators=[DataRequired()])
    cognome = StringField('Cognome', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField('Conferma Password', validators=[DataRequired(), EqualTo('password')])
    ufficio = QuerySelectField('Ufficio', query_factory=uffici_query, get_label='nome_ufficio', allow_blank=False)
    roles = QuerySelectMultipleField('Ruoli', query_factory=ruoli_query, get_label='nome_ruolo', allow_blank=False)
    responsabile = QuerySelectField('Responsabile', query_factory=responsabili_query, get_label='cognome', allow_blank=True, get_pk=lambda obj: obj.id)
    submit = SubmitField('Registra Utente')

    def validate_email(self, email):
        user = Utente.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Questa email è già stata utilizzata.')

class EditUtenteForm(FlaskForm):
    """Form per modificare un utente esistente."""
    nome = StringField('Nome', validators=[DataRequired()])
    cognome = StringField('Cognome', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Nuova Password', validators=[Optional(), EqualTo('password2', message='Le password devono corrispondere.')])
    password2 = PasswordField('Conferma Nuova Password', validators=[Optional()])
    ufficio = QuerySelectField('Ufficio', query_factory=uffici_query, get_label='nome_ufficio', allow_blank=False)
    roles = QuerySelectMultipleField('Ruoli', query_factory=ruoli_query, get_label='nome_ruolo', allow_blank=False)
    responsabile = QuerySelectField('Responsabile', query_factory=responsabili_query, get_label='cognome', allow_blank=True, get_pk=lambda obj: obj.id)
    submit = SubmitField('Salva Modifiche')

    def __init__(self, original_email, *args, **kwargs):
        super(EditUtenteForm, self).__init__(*args, **kwargs)
        self.original_email = original_email

    def validate_email(self, email):
        if email.data != self.original_email:
            user = Utente.query.filter_by(email=self.email.data).first()
            if user:
                raise ValidationError('Questa email è già in uso.')

class RichiestaSmartWorkingForm(FlaskForm):
    """Form per inviare una richiesta di smart working."""
    nome = StringField('Nome Richiesta', validators=[Optional()])
    data_inizio_periodo = DateField('Data Inizio Periodo', format='%Y-%m-%d', validators=[DataRequired()])
    data_fine_periodo = DateField('Data Fine Periodo', format='%Y-%m-%d', validators=[DataRequired()])
    
    giorni_settimana = SelectMultipleField(
        'Giorni Smart Working',
        choices=[
            ('Lunedì', 'Lunedì'),
            ('Martedì', 'Martedì'),
            ('Mercoledì', 'Mercoledì'),
            ('Giovedì', 'Giovedì'),
            ('Venerdì', 'Venerdì')
        ],
        option_widget=widgets.CheckboxInput(),
        widget=widgets.ListWidget(prefix_label=False),
        validators=[DataRequired(message='Seleziona almeno un giorno della settimana.')]
    )
    
    note_utente = TextAreaField('Note (opzionale)', validators=[Optional()])
    submit = SubmitField('Invia Richiesta Smart Working')

    def validate_data_fine_periodo(self, field):
        if field.data < self.data_inizio_periodo.data:
            raise ValidationError('La data di fine periodo non può essere precedente alla data di inizio.')

class ModificaRichiestaForm(FlaskForm):
    """Form per modificare una richiesta di smart working esistente."""
    parent_id = HiddenField('Parent ID')
    nome = StringField('Nome Modifica', validators=[Optional()])
    data_inizio_periodo = DateField('Data Inizio Periodo', format='%Y-%m-%d', validators=[DataRequired()])
    data_fine_periodo = DateField('Data Fine Periodo', format='%Y-%m-%d', validators=[DataRequired()])
    
    giorni_settimana = SelectMultipleField(
        'Giorni Smart Working',
        choices=[
            ('Lunedì', 'Lunedì'),
            ('Martedì', 'Martedì'),
            ('Mercoledì', 'Mercoledì'),
            ('Giovedì', 'Giovedì'),
            ('Venerdì', 'Venerdì')
        ],
        option_widget=widgets.CheckboxInput(),
        widget=widgets.ListWidget(prefix_label=False),
        validators=[DataRequired(message='Seleziona almeno un giorno della settimana.')]
    )
    
    note_utente = TextAreaField('Note (opzionale)', validators=[Optional()])
    submit = SubmitField('Salva Modifica')

    def validate_data_fine_periodo(self, field):
        if field.data < self.data_inizio_periodo.data:
            raise ValidationError('La data di fine periodo non può essere precedente alla data di inizio.')


class GestioneRichiesteForm(FlaskForm):
    """Form per la gestione delle richieste da parte del responsabile."""
    stato = SelectField('Stato', choices=[
        ('Ricevuta', 'Ricevuta'),
        ('Approvata', 'Approvata'),
        ('Rifiutata', 'Rifiutata')
    ], validators=[DataRequired()])
    note_responsabile = TextAreaField('Note del Responsabile (opzionale)', validators=[Optional()])
    submit = SubmitField('Aggiorna Stato Richiesta')

def utenti_query():
    return Utente.query

class CalendarFilterForm(FlaskForm):
    """Form per filtrare il calendario delle richieste di smart working."""
    ufficio = QuerySelectField('Ufficio', query_factory=uffici_query, get_label='nome_ufficio', allow_blank=True, blank_text='-- Tutti gli uffici --')
    stato = SelectField('Stato', choices=[
        ('', '-- Tutti gli stati --'),
        ('Approvata', 'Approvata'),
        ('Ricevuta', 'Ricevuta'),
        ('Rifiutata', 'Rifiutata')
    ], validators=[Optional()])
    dipendente = QuerySelectField('Dipendente', query_factory=utenti_query, get_label=lambda u: f'{u.cognome} {u.nome}', allow_blank=True, blank_text='-- Tutti i dipendenti --')
    responsabile = QuerySelectField('Responsabile', query_factory=responsabili_query, get_label=lambda u: f'{u.cognome} {u.nome}', allow_blank=True, blank_text='-- Tutti i responsabili --')
    submit = SubmitField('Filtra')
    clear = SubmitField('Pulisci Filtri')