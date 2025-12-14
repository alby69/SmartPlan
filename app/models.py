from datetime import datetime
from app import db
from werkzeug.security import check_password_hash
from flask_login import UserMixin
from sqlalchemy.orm import relationship

# Tabella di associazione per la relazione molti-a-molti tra Utente and Ruolo
utente_ruoli = db.Table('utente_ruoli',
    db.Column('utente_id', db.Integer, db.ForeignKey('utenti.id'), primary_key=True),
    db.Column('ruolo_id', db.Integer, db.ForeignKey('ruoli.id'), primary_key=True)
)

class Ruolo(db.Model):
    __tablename__ = 'ruoli'
    id = db.Column(db.Integer, primary_key=True)
    nome_ruolo = db.Column(db.String(50), unique=True, nullable=False)
    
    utenti = relationship("Utente", secondary=utente_ruoli, back_populates="roles")

    def __repr__(self):
        return f'<Ruolo {self.nome_ruolo}>'

class Ufficio(db.Model):
    __tablename__ = 'uffici'
    id = db.Column(db.Integer, primary_key=True)
    nome_ufficio = db.Column(db.String(100), unique=True, nullable=False)

    utenti = relationship("Utente", back_populates="ufficio")

    def __repr__(self):
        return f'<Ufficio {self.nome_ufficio}>'

class Utente(UserMixin, db.Model):
    __tablename__ = 'utenti'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    cognome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    
    id_ufficio = db.Column(db.Integer, db.ForeignKey('uffici.id'), nullable=False)
    id_responsabile = db.Column(db.Integer, db.ForeignKey('utenti.id'))

    # Relazioni
    ufficio = relationship("Ufficio", back_populates="utenti")
    roles = relationship("Ruolo", secondary=utente_ruoli, back_populates="utenti", lazy='dynamic')
    
    dipendenti = relationship("Utente",
                              backref=db.backref('responsabile', remote_side=[id]),
                              lazy='dynamic')
                              
    richieste = relationship("Richiesta", back_populates="utente", cascade="all, delete-orphan")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.roles.filter(Ruolo.nome_ruolo == 'Admin').count() > 0

    def __repr__(self):
        return f'<Utente {self.nome} {self.cognome}>'

class Richiesta(db.Model):
    __tablename__ = 'richieste'
    id = db.Column(db.Integer, primary_key=True)
    id_utente = db.Column(db.Integer, db.ForeignKey('utenti.id'), nullable=False)
    
    nome = db.Column(db.String(150), nullable=True) # Nome della richiesta
    parent_id = db.Column(db.Integer, db.ForeignKey('richieste.id'), nullable=True)

    data_inizio_periodo = db.Column(db.Date, nullable=False)
    data_fine_periodo = db.Column(db.Date, nullable=False)
    giorni_settimana = db.Column(db.JSON, nullable=False)
    
    stato = db.Column(db.String(20), nullable=False, default='Ricevuta', index=True)
    
    note_utente = db.Column(db.Text)
    note_responsabile = db.Column(db.Text)
    
    data_creazione = db.Column(db.DateTime, default=datetime.utcnow)
    data_ultima_modifica = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relazioni
    utente = relationship("Utente", back_populates="richieste")
    modifiche = relationship("Richiesta",
                             backref=db.backref('parent', remote_side=[id]),
                             cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Richiesta id:{self.id} da {self.id_utente} [{self.stato}]>'
