import click
from app import db
from app.models import Ruolo, Ufficio, Utente
from werkzeug.security import generate_password_hash
from flask.cli import with_appcontext
from flask_babel import _

@click.command('create-admin')
@click.argument('email')
@click.argument('password')
@click.option('--nome', default='Admin', help='Nome dell\'utente amministratore.')
@click.option('--cognome', default='User', help='Cognome dell\'utente amministratore.')
@with_appcontext
def create_admin(email, password, nome, cognome):
    """Crea un nuovo utente con ruolo di Amministratore."""
    
    # Verifica se l\'utente esiste già
    existing_user = Utente.query.filter_by(email=email).first()
    if existing_user:
        click.echo(_('Error: A user with email "%(email)s" already exists.', email=email))
        return

    # Crea il ruolo 'Admin' se non esiste
    admin_role = Ruolo.query.filter_by(nome_ruolo='Admin').first()
    if not admin_role:
        admin_role = Ruolo(nome_ruolo='Admin')
        db.session.add(admin_role)
        db.session.commit() # Commit immediato per rendere il ruolo disponibile
        click.echo(_('Role "Admin" created.'))
    
    # Crea un ufficio di esempio 'Amministrazione' se non esiste
    ufficio_admin = Ufficio.query.filter_by(nome_ufficio='Amministrazione').first()
    if not ufficio_admin:
        ufficio_admin = Ufficio(nome_ufficio='Amministrazione')
        db.session.add(ufficio_admin)
        db.session.commit() # Commit immediato per rendere l\'ufficio disponibile
        click.echo(_('Department "Amministrazione" created.'))

    # Crea l\'utente amministratore
    hashed_password = generate_password_hash(password)
    admin_user = Utente(
        nome=nome,
        cognome=cognome,
        email=email,
        password_hash=hashed_password,
        ufficio=ufficio_admin # Assegna l\'ufficio creato
    )
    admin_user.roles.append(admin_role) # Assegna il ruolo 'Admin'
    db.session.add(admin_user)
    db.session.commit()
    
    click.echo(_('Administrator user "%(name)s" with email "%(email)s" created successfully!', name=f"{nome} {cognome}", email=email))

@click.command('populate-db')
@with_appcontext
def populate_db():
    """Populates the database with sample data (Roles, Departments, Users)."""
    click.echo("Popolamento del database con dati di esempio...")

    # --- Ruoli ---
    ruoli_data = ['Admin', 'Dipendente', 'Responsabile', 'HR']
    ruoli_obj = {}
    for r_name in ruoli_data:
        ruolo = Ruolo.query.filter_by(nome_ruolo=r_name).first()
        if not ruolo:
            ruolo = Ruolo(nome_ruolo=r_name)
            db.session.add(ruolo)
            click.echo(f"  Added Role: {r_name}")
        ruoli_obj[r_name] = ruolo
    db.session.commit()

    # --- Uffici ---
    uffici_data = ['Amministrazione', 'IT', 'Marketing', 'Vendite', 'Produzione']
    uffici_obj = {}
    for u_name in uffici_data:
        ufficio = Ufficio.query.filter_by(nome_ufficio=u_name).first()
        if not ufficio:
            ufficio = Ufficio(nome_ufficio=u_name)
            db.session.add(ufficio)
            click.echo(f"  Added Department: {u_name}")
        uffici_obj[u_name] = ufficio
    db.session.commit()

    # --- Utenti ---
    # Creiamo un admin se non esiste (usando lo stesso comando ma senza interagire)
    admin_email = 'admin@smartplan.com'
    admin_user = Utente.query.filter_by(email=admin_email).first()
    if not admin_user:
        hashed_password = generate_password_hash('adminpassword')
        admin_user = Utente(
            nome='Admin', cognome='Smart', email=admin_email,
            password_hash=hashed_password, ufficio=uffici_obj['Amministrazione']
        )
        admin_user.roles.append(ruoli_obj['Admin'])
        db.session.add(admin_user)
        click.echo(f"  Added User: {admin_user.nome} {admin_user.cognome} (Admin)")
    else:
        # Assicurati che l'admin abbia il ruolo Admin
        if ruoli_obj['Admin'] not in admin_user.roles.all():
            admin_user.roles.append(ruoli_obj['Admin'])
            click.echo(f"  Admin role added to {admin_user.email}")


    # Responsabile di esempio
    resp_email = 'responsabile@smartplan.com'
    responsabile_user = Utente.query.filter_by(email=resp_email).first()
    if not responsabile_user:
        hashed_password = generate_password_hash('passresp')
        responsabile_user = Utente(
            nome='Mario', cognome='Rossi', email=resp_email,
            password_hash=hashed_password, ufficio=uffici_obj['Vendite']
        )
        responsabile_user.roles.append(ruoli_obj['Responsabile'])
        responsabile_user.roles.append(ruoli_obj['Dipendente']) # Un responsabile è anche dipendente
        db.session.add(responsabile_user)
        click.echo(f"  Added User: {responsabile_user.nome} {responsabile_user.cognome} (Manager)")
    else:
        if ruoli_obj['Responsabile'] not in responsabile_user.roles.all():
            responsabile_user.roles.append(ruoli_obj['Responsabile'])
            click.echo(f"  Manager role added to {responsabile_user.email}")


    # Dipendenti di esempio
    dipendenti_data = [
        ('Paolo', 'Verdi', 'paolo@smartplan.com', 'passdip', uffici_obj['Vendite'], [ruoli_obj['Dipendente']], responsabile_user),
        ('Laura', 'Bianchi', 'laura@smartplan.com', 'passdip', uffici_obj['Marketing'], [ruoli_obj['Dipendente']], responsabile_user),
        ('Giulia', 'Neri', 'giulia@smartplan.com', 'passdip', uffici_obj['IT'], [ruoli_obj['Dipendente']], admin_user),
    ]

    for nome, cognome, email, password, ufficio, roles, responsabile in dipendenti_data:
        user = Utente.query.filter_by(email=email).first()
        if not user:
            hashed_password = generate_password_hash(password)
            user = Utente(
                nome=nome, cognome=cognome, email=email,
                password_hash=hashed_password, ufficio=ufficio,
                responsabile=responsabile
            )
            for role in roles:
                user.roles.append(role)
            db.session.add(user)
            click.echo(f"  Added User: {nome} {cognome}")
        else:
            # Assicurati che abbia i ruoli corretti
            for role in roles:
                if role not in user.roles.all():
                    user.roles.append(role)
                    click.echo(f"  Role {role.nome_ruolo} added to {user.email}")


    db.session.commit()
    click.echo("Database population complete!")
