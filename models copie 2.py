from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# -------------------- USER --------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='utilisateur')  # admin, directeur, referent, utilisateur
    department = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    directions_managees = db.relationship('Direction', back_populates='responsable', lazy=True)
    services_managees = db.relationship('Service', back_populates='responsable', lazy=True)
    processus_geres = db.relationship('Processus', back_populates='responsable', lazy=True)
    evaluations_faites = db.relationship('EvaluationRisque', back_populates='evaluateur', foreign_keys='EvaluationRisque.evaluateur_id', lazy=True)
    validations_faites = db.relationship('EvaluationRisque', back_populates='validateur', foreign_keys='EvaluationRisque.valide_par_id', lazy=True)
    cartographies_crees = db.relationship('Cartographie', back_populates='createur', lazy=True)
    risques_crees = db.relationship('Risque', back_populates='createur', lazy=True)
    kris_geres = db.relationship('KRI', back_populates='responsable_mesure', lazy=True)
    mesures_prises = db.relationship('MesureKRI', back_populates='createur', lazy=True)
    veilles_crees = db.relationship('VeilleReglementaire', back_populates='createur', lazy=True)
    actions_conformite = db.relationship('ActionConformite', back_populates='responsable', lazy=True)

    # --- Sécurité des mots de passe ---
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# -------------------- DIRECTION --------------------
class Direction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    responsable = db.relationship('User', back_populates='directions_managees')
    services = db.relationship('Service', back_populates='direction', lazy=True)
    cartographies = db.relationship('Cartographie', back_populates='direction', lazy=True)
    processus = db.relationship('Processus', back_populates='direction', lazy=True)

# -------------------- SERVICE --------------------
class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    direction_id = db.Column(db.Integer, db.ForeignKey('direction.id'))
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    direction = db.relationship('Direction', back_populates='services')
    responsable = db.relationship('User', back_populates='services_managees')
    processus = db.relationship('Processus', back_populates='service', lazy=True)
    cartographies = db.relationship('Cartographie', back_populates='service', lazy=True)

# -------------------- CARTOGRAPHIE --------------------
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
    direction = db.relationship('Direction', back_populates='cartographies')
    service = db.relationship('Service', back_populates='cartographies')
    createur = db.relationship('User', back_populates='cartographies_crees')
    risques = db.relationship('Risque', back_populates='cartographie', lazy=True)

# -------------------- RISQUE --------------------
class Risque(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cartographie_id = db.Column(db.Integer, db.ForeignKey('cartographie.id'))
    reference = db.Column(db.String(50), unique=True, nullable=False)
    intitule = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    processus_concerne = db.Column(db.String(200))
    categorie = db.Column(db.String(100))
    type_risque = db.Column(db.String(100))
    cause_racine = db.Column(db.Text)
    consequences = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    cartographie = db.relationship('Cartographie', back_populates='risques')
    createur = db.relationship('User', back_populates='risques_crees')
    evaluations = db.relationship('EvaluationRisque', back_populates='risque', lazy=True)
    kri = db.relationship('KRI', back_populates='risque', uselist=False, lazy=True)

# -------------------- EVALUATION RISQUE --------------------
class EvaluationRisque(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    risque_id = db.Column(db.Integer, db.ForeignKey('risque.id'))
    type_evaluation = db.Column(db.String(20), nullable=False)
    evaluateur_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    impact = db.Column(db.Integer)
    probabilite = db.Column(db.Integer)
    niveau_maitrise = db.Column(db.Integer)
    commentaire = db.Column(db.Text)
    score_risque = db.Column(db.Integer)
    niveau_risque = db.Column(db.String(20))
    statut = db.Column(db.String(20), default='en_cours')
    valide_par_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date_validation = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    risque = db.relationship('Risque', back_populates='evaluations')
    evaluateur = db.relationship('User', foreign_keys=[evaluateur_id], back_populates='evaluations_faites')
    validateur = db.relationship('User', foreign_keys=[valide_par_id], back_populates='validations_faites')

# -------------------- KRI --------------------
class KRI(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    risque_id = db.Column(db.Integer, db.ForeignKey('risque.id'))
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    formule_calcul = db.Column(db.String(300))
    unite_mesure = db.Column(db.String(50))
    seuil_alerte = db.Column(db.Float)
    seuil_critique = db.Column(db.Float)
    frequence_mesure = db.Column(db.String(50))
    responsable_mesure_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    risque = db.relationship('Risque', back_populates='kri')
    responsable_mesure = db.relationship('User', back_populates='kris_geres')
    mesures = db.relationship('MesureKRI', back_populates='kri', lazy=True)

# -------------------- MESURE KRI --------------------
class MesureKRI(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    kri_id = db.Column(db.Integer, db.ForeignKey('kri.id'))
    valeur = db.Column(db.Float, nullable=False)
    date_mesure = db.Column(db.DateTime, nullable=False)
    commentaire = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    kri = db.relationship('KRI', back_populates='mesures')
    createur = db.relationship('User', back_populates='mesures_prises')

# -------------------- PROCESSUS --------------------
class Processus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    direction_id = db.Column(db.Integer, db.ForeignKey('direction.id'))
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'))
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    version = db.Column(db.String(20))
    statut = db.Column(db.String(20), default='actif')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    direction = db.relationship('Direction', back_populates='processus')
    service = db.relationship('Service', back_populates='processus')
    responsable = db.relationship('User', back_populates='processus_geres')
    etapes = db.relationship('EtapeProcessus', back_populates='processus', lazy=True)

# -------------------- ETAPE PROCESSUS --------------------
class EtapeProcessus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    processus_id = db.Column(db.Integer, db.ForeignKey('processus.id'))
    ordre = db.Column(db.Integer, nullable=False)
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    duree_estimee = db.Column(db.String(50))
    inputs = db.Column(db.Text)
    outputs = db.Column(db.Text)

    # Relations
    processus = db.relationship('Processus', back_populates='etapes')
    responsable = db.relationship('User', backref='etapes_gerees')

# -------------------- VEILLE REGLEMENTAIRE --------------------
class VeilleReglementaire(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    reference = db.Column(db.String(100))
    type_reglementation = db.Column(db.String(100))
    organisme_emetteur = db.Column(db.String(200))
    date_publication = db.Column(db.Date)
    date_application = db.Column(db.Date)
    statut = db.Column(db.String(20), default='en_vigueur')
    impact_estime = db.Column(db.String(20))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    createur = db.relationship('User', back_populates='veilles_crees')
    actions = db.relationship('ActionConformite', back_populates='veille', lazy=True)

# -------------------- ACTION CONFORMITE --------------------
class ActionConformite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    veille_id = db.Column(db.Integer, db.ForeignKey('veille_reglementaire.id'))
    description = db.Column(db.Text, nullable=False)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date_echeance = db.Column(db.Date)
    statut = db.Column(db.String(20), default='a_faire')
    date_accomplissement = db.Column(db.Date)
    commentaire = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    veille = db.relationship('VeilleReglementaire', back_populates='actions')
    responsable = db.relationship('User', back_populates='actions_conformite')

# -------------------- AUDIT --------------------
class Audit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(50), unique=True, nullable=False)
    titre = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    type_audit = db.Column(db.String(50), nullable=False)
    statut = db.Column(db.String(50), default='planifie')
    date_debut_prevue = db.Column(db.Date)
    date_fin_prevue = db.Column(db.Date)
    date_debut_reelle = db.Column(db.Date)
    date_fin_reelle = db.Column(db.Date)
    portee = db.Column(db.Text)
    objectifs = db.Column(db.Text)
    criteres = db.Column(db.Text)
    processus_id = db.Column(db.Integer, db.ForeignKey('processus.id'))
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    equipe_audit_ids = db.Column(db.String(500))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    processus = db.relationship('Processus', backref='audits')
    responsable = db.relationship('User', foreign_keys=[responsable_id], backref='audits_responsable')
    createur = db.relationship('User', foreign_keys=[created_by])

    def get_equipe_audit(self):
        if self.equipe_audit_ids:
            return User.query.filter(User.id.in_([int(id) for id in self.equipe_audit_ids.split(',')])).all()
        return []

# -------------------- CONSTATATION --------------------
class Constatation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    type_constatation = db.Column(db.String(50), nullable=False)
    gravite = db.Column(db.String(50))
    processus_concerne = db.Column(db.String(200))
    cause_racine = db.Column(db.Text)
    preuves = db.Column(db.Text)
    audit_id = db.Column(db.Integer, db.ForeignKey('audit.id'), nullable=False)
    risque_id = db.Column(db.Integer, db.ForeignKey('risque.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relations
    audit = db.relationship('Audit', backref='constatations')
    risque = db.relationship('Risque', backref='constatations')
    createur = db.relationship('User', foreign_keys=[created_by])

# -------------------- RECOMMANDATION --------------------
class Recommandation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.Text, nullable=False)
    type_recommandation = db.Column(db.String(50), nullable=False)
    delai_mise_en_oeuvre = db.Column(db.String(50))
    date_echeance = db.Column(db.Date)
    statut = db.Column(db.String(50), default='a_traiter')
    audit_id = db.Column(db.Integer, db.ForeignKey('audit.id'), nullable=False)
    constatation_id = db.Column(db.Integer, db.ForeignKey('constatation.id'))
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    audit = db.relationship('Audit', backref='recommandations')
    constatation = db.relationship('Constatation', backref='recommandations')
    responsable = db.relationship('User', foreign_keys=[responsable_id])
    createur = db.relationship('User', foreign_keys=[created_by])

# -------------------- PLAN ACTION --------------------
class PlanAction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    date_debut = db.Column(db.Date)
    date_fin_prevue = db.Column(db.Date)
    statut = db.Column(db.String(50), default='en_attente')
    audit_id = db.Column(db.Integer, db.ForeignKey('audit.id'), nullable=False)
    responsable_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    audit = db.relationship('Audit', backref='plans_action')
    responsable = db.relationship('User', foreign_keys=[responsable_id])
    createur = db.relationship('User', foreign_keys=[created_by])
