from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, PasswordField, SelectField, IntegerField,
    DateField, FloatField, BooleanField, SubmitField, RadioField
)
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional
from flask_wtf.file import FileField, FileAllowed

# Fonction de coersion sécurisée pour gérer les valeurs vides
def coerce_int_or_none(value):
    if value is None or value == '':
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None

class LoginForm(FlaskForm):
    username = StringField('Nom d’utilisateur', validators=[DataRequired()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    remember_me = BooleanField('Se souvenir de moi')
    submit = SubmitField('Se connecter')

class UserForm(FlaskForm):
    username = StringField("Nom d'utilisateur", validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    role = SelectField('Rôle', choices=[
        ('utilisateur', 'Utilisateur'),
        ('referent', 'Référent'),
        ('directeur', 'Directeur'),
        ('admin', 'Administrateur')
    ])
    department = StringField('Département')
    is_active = BooleanField('Actif')
    submit = SubmitField('Enregistrer')

class DirectionForm(FlaskForm):
    nom = StringField('Nom de la direction', validators=[DataRequired()])
    description = TextAreaField('Description')
    responsable_id = SelectField('Responsable', coerce=coerce_int_or_none, validators=[Optional()])
    submit = SubmitField('Créer la direction')

class ServiceForm(FlaskForm):
    nom = StringField('Nom du service', validators=[DataRequired()])
    description = TextAreaField('Description')
    direction_id = SelectField('Direction', coerce=coerce_int_or_none, validators=[DataRequired()])
    responsable_id = SelectField('Responsable', coerce=coerce_int_or_none, validators=[Optional()])
    submit = SubmitField('Créer le service')

class CartographieForm(FlaskForm):
    nom = StringField('Nom de la cartographie', validators=[DataRequired()])
    description = TextAreaField('Description')
    direction_id = SelectField('Direction', coerce=coerce_int_or_none, validators=[Optional()])
    service_id = SelectField('Service', coerce=coerce_int_or_none, validators=[Optional()])
    type_cartographie = RadioField('Type de cartographie', 
                                  choices=[('direction', 'Par Direction'), ('service', 'Par Service')],
                                  default='direction')
    submit = SubmitField('Créer la cartographie')

class RisqueForm(FlaskForm):
    intitule = StringField('Intitulé du risque', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    processus_concerne = StringField('Processus concerné')
    categorie = SelectField('Catégorie', choices=[
        ('', 'Sélectionnez une catégorie'),
        ('operationnel', 'Opérationnel'),
        ('financier', 'Financier'),
        ('juridique', 'Juridique'),
        ('compliance', 'Compliance'),
        ('reputation', 'Répuration'),
        ('strategique', 'Stratégique'),
        ('technologique', 'Technologique'),
        ('humain', 'Ressources Humaines'),
        ('environnemental', 'Environnemental')
    ], validators=[DataRequired()])
    type_risque = SelectField('Type de risque', choices=[
        ('', 'Sélectionnez un type'),
        ('inne', 'Inné'),
        ('residuel', 'Résiduel'),
        ('speculatif', 'Spéculatif')
    ], validators=[DataRequired()])
    cause_racine = TextAreaField('Cause racine')
    consequences = TextAreaField('Conséquences')
    submit = SubmitField('Créer le risque')

class EvaluationForm(FlaskForm):
    impact = SelectField('Impact', choices=[
        (0, 'Sélectionnez un niveau'),
        (1, '1 - Négligeable'),
        (2, '2 - Mineur'),
        (3, '3 - Modéré'),
        (4, '4 - Important'),
        (5, '5 - Critique')
    ], coerce=int, validators=[DataRequired()])
    probabilite = SelectField('Probabilité', choices=[
        (0, 'Sélectionnez un niveau'),
        (1, '1 - Très rare'),
        (2, '2 - Rare'),
        (3, '3 - Possible'),
        (4, '4 - Probable'),
        (5, '5 - Très probable')
    ], coerce=int, validators=[DataRequired()])
    niveau_maitrise = SelectField('Niveau de maîtrise', choices=[
        (0, 'Sélectionnez un niveau'),
        (1, '1 - Insuffisant'),
        (2, '2 - Partiel'),
        (3, '3 - Adéquat'),
        (4, '4 - Bon'),
        (5, '5 - Excellent')
    ], coerce=int, validators=[DataRequired()])
    commentaire = TextAreaField('Commentaire')
    submit = SubmitField('Enregistrer l\'évaluation')

class KRIForm(FlaskForm):
    nom = StringField('Nom du KRI', validators=[DataRequired()])
    description = TextAreaField('Description')
    formule_calcul = StringField('Formule de calcul')
    unite_mesure = StringField('Unité de mesure')
    seuil_alerte = FloatField("Seuil d'alerte")
    seuil_critique = FloatField('Seuil critique')
    frequence_mesure = SelectField('Fréquence de mesure', choices=[
        ('quotidien', 'Quotidien'),
        ('hebdomadaire', 'Hebdomadaire'),
        ('mensuel', 'Mensuel'),
        ('trimestriel', 'Trimestriel'),
        ('annuel', 'Annuel')
    ])
    responsable_mesure_id = SelectField('Responsable de mesure', coerce=coerce_int_or_none, validators=[Optional()])
    submit = SubmitField('Créer le KRI')

class ProcessusForm(FlaskForm):
    nom = StringField('Nom du processus', validators=[DataRequired()])
    description = TextAreaField('Description')
    direction_id = SelectField('Direction', coerce=coerce_int_or_none, validators=[Optional()])
    service_id = SelectField('Service', coerce=coerce_int_or_none, validators=[Optional()])
    responsable_id = SelectField('Responsable', coerce=coerce_int_or_none, validators=[Optional()])
    version = StringField('Version')
    statut = SelectField('Statut', choices=[
        ('actif', 'Actif'),
        ('inactif', 'Inactif'),
        ('archive', 'Archivé')
    ])
    submit = SubmitField('Créer le processus')

class VeilleReglementaireForm(FlaskForm):
    titre = StringField('Titre', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    reference = StringField('Référence')
    type_reglementation = SelectField('Type de réglementation', choices=[
        ('nationale', 'Nationale'),
        ('europeenne', 'Européenne'),
        ('internationale', 'Internationale'),
        ('sectorielle', 'Sectorielle')
    ])
    organisme_emetteur = StringField('Organisme émetteur')
    date_publication = DateField('Date de publication')
    date_application = DateField("Date d'application")
    statut = SelectField('Statut', choices=[
        ('en_vigueur', 'En vigueur'),
        ('abroge', 'Abrogé'),
        ('modifie', 'Modifié'),
        ('projet', 'Projet')
    ])
    impact_estime = SelectField('Impact estimé', choices=[
        ('faible', 'Faible'),
        ('moyen', 'Moyen'),
        ('eleve', 'Élevé')
    ])
    submit = SubmitField('Ajouter la veille')


class VeilleReglementaireForm(FlaskForm):
    titre = StringField('Titre', validators=[DataRequired()])
    description = TextAreaField('Description')
    reference = StringField('Référence')
    type_reglementation = SelectField('Type', choices=[
        ('', 'Sélectionnez un type'),
        ('loi', 'Loi'),
        ('decret', 'Décret'),
        ('arrete', 'Arrêté'),
        ('norme', 'Norme'),
        ('directive', 'Directive'),
        ('autre', 'Autre')
    ], validators=[DataRequired()])
    organisme_emetteur = StringField('Organisme émetteur')
    date_publication = DateField('Date de publication')
    date_application = DateField('Date d\'application')
    statut = SelectField('Statut', choices=[
        ('', 'Sélectionnez un statut'),
        ('projet', 'Projet'),
        ('en_vigueur', 'En vigueur'),
        ('abroge', 'Abrogé'),
        ('modifie', 'Modifié')
    ], validators=[DataRequired()])
    impact_estime = SelectField('Impact estimé', choices=[
        ('', 'Sélectionnez un impact'),
        ('faible', 'Faible'),
        ('moyen', 'Moyen'),
        ('eleve', 'Élevé')
    ])
    submit = SubmitField('Enregistrer')

class ProcessusForm(FlaskForm):
    nom = StringField('Nom du processus', validators=[DataRequired()])
    description = TextAreaField('Description')
    direction_id = SelectField('Direction', coerce=int)
    service_id = SelectField('Service', coerce=int)
    responsable_id = SelectField('Responsable', coerce=int)
    version = StringField('Version')
    statut = SelectField('Statut', choices=[
        ('', 'Sélectionnez un statut'),
        ('actif', 'Actif'),
        ('developpement', 'En développement'),
        ('inactif', 'Inactif'),
        ('archive', 'Archivé')
    ], validators=[DataRequired()])
    submit = SubmitField('Enregistrer')

class AuditForm(FlaskForm):
    titre = StringField('Titre de l\'audit', validators=[DataRequired()])
    description = TextAreaField('Description')
    type_audit = SelectField('Type d\'audit', choices=[
        ('', 'Sélectionnez un type'),
        ('interne', 'Interne'),
        ('externe', 'Externe'),
        ('qualite', 'Qualité'),
        ('conformite', 'Conformité'),
        ('securite', 'Sécurité'),
        ('financier', 'Financier'),
        ('operationnel', 'Opérationnel')
    ], validators=[DataRequired()])
    processus_id = SelectField('Processus audité', coerce=coerce_int_or_none, validators=[Optional()])
    responsable_id = SelectField('Responsable', coerce=coerce_int_or_none, validators=[Optional()])
    date_debut_prevue = DateField('Date de début prévue', format='%Y-%m-%d', validators=[Optional()])
    date_fin_prevue = DateField('Date de fin prévue', format='%Y-%m-%d', validators=[Optional()])
    portee = TextAreaField('Portée de l\'audit')
    objectifs = TextAreaField('Objectifs')
    criteres = TextAreaField('Critères')
    submit = SubmitField('Créer l\'audit')


class ActionConformiteForm(FlaskForm):
    description = TextAreaField('Description', validators=[DataRequired()])
    responsable_id = SelectField('Responsable', coerce=coerce_int_or_none, validators=[DataRequired()])
    date_echeance = DateField("Date d'échéance", validators=[DataRequired()])
    statut = SelectField('Statut', choices=[
        ('a_faire', 'À faire'),
        ('en_cours', 'En cours'),
        ('termine', 'Terminé'),
        ('retarde', 'Retardé')
    ])
    commentaire = TextAreaField('Commentaire')
    submit = SubmitField('Ajouter l\'action')

    
