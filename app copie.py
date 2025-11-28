from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Direction, Service, Cartographie, Risque, EvaluationRisque, KRI, Processus, VeilleReglementaire, ActionConformite
from forms import LoginForm, UserForm, DirectionForm, ServiceForm, CartographieForm, RisqueForm, EvaluationForm, KRIForm, ProcessusForm, VeilleReglementaireForm, ActionConformiteForm
from utils import calculer_niveau_risque, generer_matrice_risques, generer_tableau_bordeaux, calculer_tendance_kri, generer_rapport_conformite
from config import Config
import os
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

# Initialisation des extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Création des tables au premier lancement
with app.app_context():
    db.create_all()
    
    # Créer un admin par défaut si aucun utilisateur n'existe
    if not User.query.first():
        admin = User(
            username='admin',
            email='admin@entreprise.com',
            role='admin',
            department='Direction Générale'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

# Routes d'authentification
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user and user.check_password(form.password.data) and user.is_active:
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Nom d\'utilisateur ou mot de passe incorrect', 'error')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# Routes principales
@app.route('/')
@login_required
def dashboard():
    # Statistiques pour le tableau de bord
    total_risques = Risque.query.count()
    total_kri = KRI.query.count()
    total_processus = Processus.query.count()
    veilles_actives = VeilleReglementaire.query.filter_by(statut='en_vigueur').count()
    
    # Cartographies pour les actions rapides
    cartographies = Cartographie.query.all()
    
    # Risques critiques
    risques_critiques = []
    for risque in Risque.query.all():
        evaluation_validee = EvaluationRisque.query.filter_by(
            risque_id=risque.id, 
            statut='valide'
        ).order_by(EvaluationRisque.created_at.desc()).first()
        
        if evaluation_validee and evaluation_validee.niveau_risque == 'Critique':
            risques_critiques.append(risque)
    
    # Actions en retard
    actions_retardees = ActionConformite.query.filter(
        ActionConformite.date_echeance < datetime.now().date(),
        ActionConformite.statut.in_(['a_faire', 'en_cours'])
    ).count()
    
    return render_template('dashboard.html',
                         total_risques=total_risques,
                         total_kri=total_kri,
                         total_processus=total_processus,
                         veilles_actives=veilles_actives,
                         risques_critiques=risques_critiques,
                         actions_retardees=actions_retardees,
                         cartographies=cartographies)

# Module Cartographie des Risques
@app.route('/cartographie')
@login_required
def liste_cartographies():
    cartographies = Cartographie.query.all()
    return render_template('cartographie/liste.html', cartographies=cartographies)
@app.route('/cartographie/nouvelle', methods=['GET', 'POST'])
@login_required
def nouvelle_cartographie():
    form = CartographieForm()
    
    # Remplir uniquement les champs qui existent dans le formulaire
    form.direction_id.choices = [('', 'Sélectionnez une direction')] + [(d.id, d.nom) for d in Direction.query.all()]
    form.service_id.choices = [('', 'Sélectionnez un service')]
    

    if form.validate_on_submit():
        type_cartographie = request.form.get('type_cartographie', 'direction')
        direction_id = form.direction_id.data if form.direction_id.data else None
        service_id = form.service_id.data if type_cartographie == 'service' and form.service_id.data else None
        
        # Validation supplémentaire
        if not direction_id:
            flash('Veuillez sélectionner une direction', 'error')
            return render_template('cartographie/form.html', form=form)
            
        if type_cartographie == 'service' and not service_id:
            flash('Veuillez sélectionner un service pour une cartographie par service', 'error')
            return render_template('cartographie/form.html', form=form)
        
        cartographie = Cartographie(
            nom=form.nom.data,
            description=form.description.data,
            direction_id=direction_id,
            service_id=service_id,
            created_by=current_user.id
        )
        db.session.add(cartographie)
        db.session.commit()
        flash('Cartographie créée avec succès', 'success')
        return redirect(url_for('liste_cartographies'))
    
    return render_template('cartographie/form.html', form=form)

@app.route('/api/services/<int:direction_id>')
@login_required
def api_services_par_direction(direction_id):
    services = Service.query.filter_by(direction_id=direction_id).all()
    return jsonify([{'id': s.id, 'nom': s.nom} for s in services])

@app.route('/cartographie/<int:id>')
@login_required
def detail_cartographie(id):
    cartographie = Cartographie.query.get_or_404(id)
    matrice_image = generer_matrice_risques(
        [e for r in cartographie.risques for e in r.evaluations if e.statut == 'valide']
    )
    tableau_bordeaux = generer_tableau_bordeaux(cartographie.risques)
    
    return render_template('cartographie/detail.html',
                         cartographie=cartographie,
                         matrice_image=matrice_image,
                         tableau_bordeaux=tableau_bordeaux)

@app.route('/risque/nouveau/<int:cartographie_id>', methods=['GET', 'POST'])
@login_required
def nouveau_risque(cartographie_id):
    form = RisqueForm()
    
    if form.validate_on_submit():
        # Générer une référence automatique
        dernier_risque = Risque.query.order_by(Risque.id.desc()).first()
        nouvelle_ref = f"RISQ-{dernier_risque.id + 1:04d}" if dernier_risque else "RISQ-0001"
        
        risque = Risque(
            reference=nouvelle_ref,
            intitule=form.intitule.data,
            description=form.description.data,
            processus_concerne=form.processus_concerne.data,
            categorie=form.categorie.data,
            type_risque=form.type_risque.data,
            cause_racine=form.cause_racine.data,
            consequences=form.consequences.data,
            cartographie_id=cartographie_id,
            created_by=current_user.id
        )
        db.session.add(risque)
        db.session.commit()
        flash('Risque créé avec succès', 'success')
        return redirect(url_for('detail_cartographie', id=cartographie_id))
    
    return render_template('cartographie/risque_form.html', form=form, cartographie_id=cartographie_id)

@app.route('/risque/<int:id>/evaluation', methods=['GET', 'POST'])
@login_required
def evaluer_risque(id):
    risque = Risque.query.get_or_404(id)
    form = EvaluationForm()
    
    if form.validate_on_submit():
        score_risque = form.impact.data * form.probabilite.data
        niveau_risque, couleur = calculer_niveau_risque(form.impact.data, form.probabilite.data)
        
        evaluation = EvaluationRisque(
            risque_id=id,
            type_evaluation='pre_evaluation',
            evaluateur_id=current_user.id,
            impact=form.impact.data,
            probabilite=form.probabilite.data,
            niveau_maitrise=form.niveau_maitrise.data,
            commentaire=form.commentaire.data,
            score_risque=score_risque,
            niveau_risque=niveau_risque
        )
        
        db.session.add(evaluation)
        db.session.commit()
        flash('Évaluation enregistrée avec succès', 'success')
        return redirect(url_for('detail_cartographie', id=risque.cartographie_id))
    
    return render_template('cartographie/evaluation.html', form=form, risque=risque)

# Module KRI
@app.route('/kri')
@login_required
def liste_kri():
    kris = KRI.query.all()
    
    # Calcul des tendances
    for kri in kris:
        kri.tendance = calculer_tendance_kri(kri.mesures)
    
    return render_template('kri/liste.html', kris=kris)

@app.route('/admin/directions')
def admin_directions():
    directions = Direction.query.all()  # Exemple : récupérer les directions
    return render_template('admin_directions.html', directions=directions)



@app.route('/export_risques')
def export_risques():
    # Exemple : export en CSV
    from flask import send_file
    # Génère ton fichier ici (ou récupère depuis utils.py)
    chemin_fichier = "exports/risques.csv"
    return send_file(chemin_fichier, as_attachment=True)


@app.route('/kri/nouveau/<int:risque_id>', methods=['GET', 'POST'])
@login_required
def nouveau_kri(risque_id):
    form = KRIForm()
    form.responsable_mesure_id.choices = [(u.id, u.username) for u in User.query.all()]
    
    if form.validate_on_submit():
        kri = KRI(
            risque_id=risque_id,
            nom=form.nom.data,
            description=form.description.data,
            formule_calcul=form.formule_calcul.data,
            unite_mesure=form.unite_mesure.data,
            seuil_alerte=form.seuil_alerte.data,
            seuil_critique=form.seuil_critique.data,
            frequence_mesure=form.frequence_mesure.data,
            responsable_mesure_id=form.responsable_mesure_id.data
        )
        db.session.add(kri)
        db.session.commit()
        flash('KRI créé avec succès', 'success')
        return redirect(url_for('liste_kri'))
    
    return render_template('kri/form.html', form=form, risque_id=risque_id)

# Module Processus
@app.route('/processus')
@login_required
def liste_processus():
    processus = Processus.query.all()
    return render_template('process/liste.html', processus=processus)

@app.route('/processus/nouveau', methods=['GET', 'POST'])
@login_required
def nouveau_processus():
    form = ProcessusForm()
    form.direction_id.choices = [(d.id, d.nom) for d in Direction.query.all()]
    form.service_id.choices = [(s.id, s.nom) for s in Service.query.all()]
    form.responsable_id.choices = [(u.id, u.username) for u in User.query.all()]
    
    if form.validate_on_submit():
        processus = Processus(
            nom=form.nom.data,
            description=form.description.data,
            direction_id=form.direction_id.data,
            service_id=form.service_id.data,
            responsable_id=form.responsable_id.data,
            version=form.version.data,
            statut=form.statut.data
        )
        db.session.add(processus)
        db.session.commit()
        flash('Processus créé avec succès', 'success')
        return redirect(url_for('liste_processus'))
    
    return render_template('process/form.html', form=form)

# Module Veille Réglementaire
@app.route('/veille')
@login_required
def veille_reglementaire():
    veilles = VeilleReglementaire.query.all()
    rapport = generer_rapport_conformite(
        ActionConformite.query.all()
    )
    
    return render_template('veille/liste.html', veilles=veilles, rapport=rapport)

@app.route('/veille/nouvelle', methods=['GET', 'POST'])
@login_required
def nouvelle_veille():
    form = VeilleReglementaireForm()
    
    if form.validate_on_submit():
        veille = VeilleReglementaire(
            titre=form.titre.data,
            description=form.description.data,
            reference=form.reference.data,
            type_reglementation=form.type_reglementation.data,
            organisme_emetteur=form.organisme_emetteur.data,
            date_publication=form.date_publication.data,
            date_application=form.date_application.data,
            statut=form.statut.data,
            impact_estime=form.impact_estime.data,
            created_by=current_user.id
        )
        db.session.add(veille)
        db.session.commit()
        flash('Veille réglementaire ajoutée avec succès', 'success')
        return redirect(url_for('veille_reglementaire'))
    
    return render_template('veille/form.html', form=form)

# API pour les données
@app.route('/api/risques/critiques')
@login_required
def api_risques_critiques():
    risques_critiques = []
    for risque in Risque.query.all():
        evaluation = EvaluationRisque.query.filter_by(
            risque_id=risque.id, 
            statut='valide'
        ).order_by(EvaluationRisque.created_at.desc()).first()
        
        if evaluation and evaluation.niveau_risque in ['Élevé', 'Critique']:
            risques_critiques.append({
                'id': risque.id,
                'reference': risque.reference,
                'intitule': risque.intitule,
                'niveau_risque': evaluation.niveau_risque,
                'score': evaluation.score_risque
            })
    
    return jsonify(risques_critiques)

# Routes pour l'administration
@app.route('/admin/utilisateurs')
@login_required
def liste_utilisateurs():
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    users = User.query.all()
    return render_template('admin/utilisateurs.html', users=users)

@app.route('/admin/utilisateur/creer', methods=['POST'])
@login_required
def creer_utilisateur():
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    username = request.form['username']
    email = request.form['email']
    role = request.form['role']
    department = request.form.get('department')
    password = request.form['password']
    confirm_password = request.form['confirm_password']
    
    if password != confirm_password:
        flash('Les mots de passe ne correspondent pas', 'error')
        return redirect(url_for('liste_utilisateurs'))
    
    if User.query.filter_by(username=username).first():
        flash('Ce nom d\'utilisateur existe déjà', 'error')
        return redirect(url_for('liste_utilisateurs'))
    
    user = User(
        username=username,
        email=email,
        role=role,
        department=department
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    flash('Utilisateur créé avec succès', 'success')
    return redirect(url_for('liste_utilisateurs'))

@app.route('/admin/utilisateur/<int:user_id>/modifier', methods=['POST'])
@login_required
def modifier_utilisateur(user_id):
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    user = User.query.get_or_404(user_id)
    user.username = request.form['username']
    user.email = request.form['email']
    user.role = request.form['role']
    user.department = request.form.get('department')
    user.is_active = 'is_active' in request.form
    
    if request.form['password']:
        user.set_password(request.form['password'])
    
    db.session.commit()
    flash('Utilisateur modifié avec succès', 'success')
    return redirect(url_for('liste_utilisateurs'))

@app.route('/admin/utilisateur/<int:user_id>/toggle', methods=['POST'])
@login_required
def toggle_user(user_id):
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('Vous ne pouvez pas désactiver votre propre compte', 'error')
        return redirect(url_for('liste_utilisateurs'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'activé' if user.is_active else 'désactivé'
    flash(f'Utilisateur {status} avec succès', 'success')
    return redirect(url_for('liste_utilisateurs'))

# Routes pour les rapports
@app.route('/rapports')
@login_required
def rapports():
    # Statistiques de base
    total_risques = Risque.query.count()
    total_kri = KRI.query.count()
    total_processus = Processus.query.count()
    
    # Risques par catégorie
    risques_par_categorie = db.session.query(
        Risque.categorie, 
        db.func.count(Risque.id)
    ).group_by(Risque.categorie).all()
    
    # Évaluations récentes
    evaluations_recentes = EvaluationRisque.query.filter(
        EvaluationRisque.created_at >= datetime.now() - timedelta(days=30)
    ).count()
    
    # Top risques critiques
    top_risques = []
    for risque in Risque.query.all():
        derniere_eval = EvaluationRisque.query.filter_by(
            risque_id=risque.id, 
            statut='valide'
        ).order_by(EvaluationRisque.created_at.desc()).first()
        
        if derniere_eval and derniere_eval.niveau_risque in ['Élevé', 'Critique']:
            top_risques.append({
                'reference': risque.reference,
                'intitule': risque.intitule,
                'score': derniere_eval.score_risque,
                'cartographie_nom': risque.cartographie.nom
            })
    
    # Trier par score décroissant et prendre les 5 premiers
    top_risques = sorted(top_risques, key=lambda x: x['score'], reverse=True)[:5]
    
    # Générer matrice consolidée
    toutes_evaluations = EvaluationRisque.query.filter_by(statut='valide').all()
    matrice_consolidee = generer_matrice_risques(toutes_evaluations)
    
    return render_template('rapports/index.html',
                         total_risques=total_risques,
                         total_kri=total_kri,
                         total_processus=total_processus,
                         risques_par_categorie=risques_par_categorie,
                         evaluations_recentes=evaluations_recentes,
                         top_risques=top_risques,
                         matrice_consolidee=matrice_consolidee,
                         stats_directions=[],
                         taux_couverture_kri=65,
                         delai_moyen_evaluation=7,
                         actions_retardees=2,
                         taux_processus_documentes=80)

# Route pour la page d'accueil publique
@app.route('/accueil')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

# Routes pour les services
@app.route('/admin/service/nouveau/<int:direction_id>', methods=['GET', 'POST'])
@login_required
def nouveau_service(direction_id):
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    form = ServiceForm()
    form.direction_id.choices = [(d.id, d.nom) for d in Direction.query.all()]
    form.responsable_id.choices = [(u.id, u.username) for u in User.query.all()]
    
    # Pré-sélectionner la direction
    form.direction_id.data = direction_id
    
    if form.validate_on_submit():
        service = Service(
            nom=form.nom.data,
            description=form.description.data,
            direction_id=form.direction_id.data,
            responsable_id=form.responsable_id.data
        )
        db.session.add(service)
        db.session.commit()
        flash('Service créé avec succès', 'success')
        return redirect(url_for('admin_directions'))
    
    return render_template('admin/service_form.html', form=form)

@app.route('/admin/direction/<int:direction_id>/modifier', methods=['POST'])
@login_required
def modifier_direction(direction_id):
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    direction = Direction.query.get_or_404(direction_id)
    direction.nom = request.form['nom']
    direction.description = request.form['description']
    direction.responsable_id = request.form['responsable_id'] or None
    
    db.session.commit()
    flash('Direction modifiée avec succès', 'success')
    return redirect(url_for('admin_directions'))

# Route pour les étapes de processus
@app.route('/processus/<int:processus_id>/etape/ajouter', methods=['POST'])
@login_required
def ajouter_etape(processus_id):
    processus = Processus.query.get_or_404(processus_id)
    
    etape = EtapeProcessus(
        processus_id=processus_id,
        ordre=int(request.form['ordre']),
        nom=request.form['nom'],
        description=request.form.get('description'),
        responsable_id=request.form.get('responsable_id') or None,
        duree_estimee=request.form.get('duree_estimee'),
        inputs=request.form.get('inputs'),
        outputs=request.form.get('outputs')
    )
    
    db.session.add(etape)
    db.session.commit()
    flash('Étape ajoutée avec succès', 'success')
    return redirect(url_for('detail_processus', id=processus_id))

@app.route('/etape/<int:id>/modifier', methods=['POST'])
@login_required
def modifier_etape(id):
    etape = EtapeProcessus.query.get_or_404(id)
    
    etape.nom = request.form['nom']
    etape.description = request.form.get('description')
    etape.duree_estimee = request.form.get('duree_estimee')
    
    db.session.commit()
    flash('Étape modifiée avec succès', 'success')
    return redirect(url_for('detail_processus', id=etape.processus_id))

@app.route('/api/kri/evolution/<int:kri_id>')
@login_required
def api_kri_evolution(kri_id):
    kri = KRI.query.get_or_404(kri_id)
    mesures = sorted(kri.mesures, key=lambda x: x.date_mesure)
    
    data = {
        'dates': [m.date_mesure.strftime('%Y-%m-%d') for m in mesures],
        'valeurs': [m.valeur for m in mesures],
        'seuil_alerte': kri.seuil_alerte,
        'seuil_critique': kri.seuil_critique
    }
    
    return jsonify(data)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
