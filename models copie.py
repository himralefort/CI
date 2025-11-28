from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='utilisateur')  # admin, directeur, referent, utilisateur
    department = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Direction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    responsable = db.relationship('User', backref='directions_managees')
    services = db.relationship('Service', backref='direction', lazy=True)
    cartographies = db.relationship('Cartographie', backref='direction', lazy=True)

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    direction_id = db.Column(db.Integer, db.ForeignKey('direction.id'))
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    responsable = db.relationship('User', backref='services_managees')

class Cartographie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    direction_id = db.Column(db.Integer, db.ForeignKey('direction.id'))
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    service = db.relationship('Service', backref='cartographies')
    createur = db.relationship('User', backref='cartographies_crees')
    risques = db.relationship('Risque', backref='cartographie', lazy=True)

class Risque(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cartographie_id = db.Column(db.Integer, db.ForeignKey('cartographie.id'))
    reference = db.Column(db.String(50), unique=True, nullable=False)
    intitule = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    processus_concerne = db.Column(db.String(200))
    categorie = db.Column(db.String(100))  # Opérationnel, Financier, Juridique, etc.
    type_risque = db.Column(db.String(100))  # Innée, Résiduel, etc.
    cause_racine = db.Column(db.Text)
    consequences = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    createur = db.relationship('User', backref='risques_crees')
    evaluations = db.relationship('EvaluationRisque', backref='risque', lazy=True)
    kri = db.relationship('KRI', backref='risque', uselist=False, lazy=True)

class EvaluationRisque(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    risque_id = db.Column(db.Integer, db.ForeignKey('risque.id'))
    type_evaluation = db.Column(db.String(20), nullable=False)  # 'pre_evaluation' ou 'validation'
    evaluateur_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    # Cotation
    impact = db.Column(db.Integer)  # 1-5
    probabilite = db.Column(db.Integer)  # 1-5
    niveau_maitrise = db.Column(db.Integer)  # 1-5
    commentaire = db.Column(db.Text)
    
    # Calcul du risque
    score_risque = db.Column(db.Integer)  # impact * probabilité
    niveau_risque = db.Column(db.String(20))  # Faible, Moyen, Élevé, Critique
    
    # Validation
    statut = db.Column(db.String(20), default='en_cours')  # en_cours, valide, rejete
    valide_par_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date_validation = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    evaluateur = db.relationship('User', foreign_keys=[evaluateur_id], backref='evaluations_faites')
    validateur = db.relationship('User', foreign_keys=[valide_par_id], backref='validations_faites')

class KRI(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    risque_id = db.Column(db.Integer, db.ForeignKey('risque.id'))
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    formule_calcul = db.Column(db.String(300))
    unite_mesure = db.Column(db.String(50))
    seuil_alerte = db.Column(db.Float)
    seuil_critique = db.Column(db.Float)
    frequence_mesure = db.Column(db.String(50))  # Quotidien, Hebdomadaire, Mensuel, etc.
    responsable_mesure_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    responsable_mesure = db.relationship('User', backref='kris_geres')
    mesures = db.relationship('MesureKRI', backref='kri', lazy=True)

class MesureKRI(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    kri_id = db.Column(db.Integer, db.ForeignKey('kri.id'))
    valeur = db.Column(db.Float, nullable=False)
    date_mesure = db.Column(db.DateTime, nullable=False)
    commentaire = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    createur = db.relationship('User', backref='mesures_prises')

class Processus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    direction_id = db.Column(db.Integer, db.ForeignKey('direction.id'))
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'))
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    version = db.Column(db.String(20))
    statut = db.Column(db.String(20), default='actif')  # actif, inactif, archive
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    direction = db.relationship('Direction', backref='processus')
    service = db.relationship('Service', backref='processus')
    responsable = db.relationship('User', backref='processus_geres')
    etapes = db.relationship('EtapeProcessus', backref='processus', lazy=True)

class EtapeProcessus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    processus_id = db.Column(db.Integer, db.ForeignKey('processus.id'))
    ordre = db.Column(db.Integer, nullable=False)
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    duree_estimee = db.Column(db.String(50))  # en heures, jours, etc.
    inputs = db.Column(db.Text)
    outputs = db.Column(db.Text)
    
    responsable = db.relationship('User', backref='etapes_gerees')

class VeilleReglementaire(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    reference = db.Column(db.String(100))
    type_reglementation = db.Column(db.String(100))  # Nationale, Européenne, Internationale, etc.
    organisme_emetteur = db.Column(db.String(200))
    date_publication = db.Column(db.Date)
    date_application = db.Column(db.Date)
    statut = db.Column(db.String(20), default='en_vigueur')  # en_vigueur, abroge, modifie
    impact_estime = db.Column(db.String(20))  # Faible, Moyen, Élevé
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    createur = db.relationship('User', backref='veilles_crees')
    actions = db.relationship('ActionConformite', backref='veille', lazy=True)

class ActionConformite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    veille_id = db.Column(db.Integer, db.ForeignKey('veille_reglementaire.id'))
    description = db.Column(db.Text, nullable=False)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date_echeance = db.Column(db.Date)
    statut = db.Column(db.String(20), default='a_faire')  # a_faire, en_cours, termine, retarde
    date_accomplissement = db.Column(db.Date)
    commentaire = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    responsable = db.relationship('User', backref='actions_conformite')
