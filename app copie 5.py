from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import (
    db, User, Direction, Service, Cartographie, Risque, EvaluationRisque,
    KRI, Processus, VeilleReglementaire, ActionConformite, EtapeProcessus, MesureKRI
)
from forms import (
    LoginForm, UserForm, DirectionForm, ServiceForm, CartographieForm, RisqueForm,
    EvaluationForm, KRIForm, ProcessusForm, VeilleReglementaireForm, ActionConformiteForm
)
# import utils de façon robuste (si la fonction n'existe pas, on évite l'erreur au démarrage)
from utils import (
    calculer_niveau_risque,
    generer_matrice_risques,
    generer_tableau_bordeaux,
    calculer_tendance_kri,
    generer_rapport_conformite
)
try:
    # fonction optionnelle — ne plante pas si absente
    from utils import generer_matrice_risque_specifique
except ImportError:
    generer_matrice_risque_specifique = None

from config import Config
import os
from datetime import datetime, timedelta
from models import User, Audit, PlanAction, Constatation, Recommandation
from forms import AuditForm

app = Flask(__name__)
app.config.from_object(Config)

# Initialisation des extensions
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'

@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(int(user_id))
    except Exception:
        return None

# Création des tables au premier lancement (utile en dev)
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

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow}  # ← note qu'on retourne la fonction, pas le résultat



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
    # Statistiques principales
    total_risques = Risque.query.count()
    total_kri = KRI.query.count()
    total_processus = Processus.query.count()
    veilles_actives = VeilleReglementaire.query.filter_by(statut='en_vigueur').count()
    
    # Calcul des risques par niveau avec la dernière évaluation
    risques_faibles = 0
    risques_moyens = 0
    risques_eleves = 0
    risques_critiques_list = []
    
    for risque in Risque.query.all():
        # Récupérer la DERNIÈRE évaluation (même non validée)
        derniere_eval = EvaluationRisque.query.filter_by(
            risque_id=risque.id
        ).order_by(EvaluationRisque.created_at.desc()).first()
        
        if derniere_eval:
            if derniere_eval.niveau_risque == 'Faible':
                risques_faibles += 1
            elif derniere_eval.niveau_risque == 'Moyen':
                risques_moyens += 1
            elif derniere_eval.niveau_risque == 'Élevé':
                risques_eleves += 1
            elif derniere_eval.niveau_risque == 'Critique':
                risques_critiques_list.append({
                    'risque': risque,
                    'evaluation': derniere_eval
                })
        else:
            # Si pas d'évaluation, compter comme non évalué
            pass
    
    # Actions en retard
    actions_retardees = ActionConformite.query.filter(
        ActionConformite.date_echeance < datetime.now().date(),
        ActionConformite.statut.in_(['a_faire', 'en_cours'])
    ).count()
    
    # Cartographies pour les actions rapides
    cartographies = Cartographie.query.order_by(Cartographie.created_at.desc()).limit(5).all()
    
    # KRI en alerte - CORRIGÉ
    kri_alertes = 0
    for kri in KRI.query.all():
        if kri.mesures:
            derniere_mesure = max(kri.mesures, key=lambda x: x.date_mesure)
            # Vérifier si la valeur dépasse le seuil d'alerte
            if kri.seuil_alerte and derniere_mesure.valeur >= kri.seuil_alerte:
                kri_alertes += 1
    
    # Processus actifs
    processus_actifs = Processus.query.filter_by(statut='actif').count()
    
    # Calcul des indicateurs - CORRIGÉ
    total_risques_evalues = Risque.query.filter(Risque.evaluations.any()).count()
    taux_couverture_kri = round((KRI.query.count() / total_risques_evalues * 100)) if total_risques_evalues > 0 else 0
    
    # Calcul du délai moyen d'évaluation - CORRIGÉ
    evaluations_recentes = EvaluationRisque.query.filter(
        EvaluationRisque.created_at >= datetime.now() - timedelta(days=30)
    ).all()
    
    if evaluations_recentes:
        dates_evaluations = [e.created_at for e in evaluations_recentes]
        # Conversion en timestamp pour calculer la moyenne
        moy_ts = sum(d.timestamp() for d in dates_evaluations) / len(dates_evaluations)
        date_moyenne = datetime.fromtimestamp(moy_ts)
        delai_moyen_evaluation = (datetime.now() - date_moyenne).days
    else:
        delai_moyen_evaluation = 0
    
    # Taux de processus documentés - CORRIGÉ
    processus_avec_etapes = Processus.query.filter(Processus.etapes.any()).count()
    taux_processus_documentes = round((processus_avec_etapes / total_processus * 100)) if total_processus > 0 else 0
    
    # Taux de conformité - CORRIGÉ
    total_actions = ActionConformite.query.count()
    actions_terminees = ActionConformite.query.filter_by(statut='termine').count()
    taux_conformite = round((actions_terminees / total_actions * 100)) if total_actions > 0 else 100
    
    return render_template('dashboard.html',
                         total_risques=total_risques,
                         total_kri=total_kri,
                         total_processus=total_processus,
                         veilles_actives=veilles_actives,
                         risques_critiques=risques_critiques_list,
                         actions_retardees=actions_retardees,
                         cartographies=cartographies,
                         kri_alertes=kri_alertes,
                         processus_actifs=processus_actifs,
                         taux_couverture_kri=taux_couverture_kri,
                         delai_moyen_evaluation=delai_moyen_evaluation,
                         taux_processus_documentes=taux_processus_documentes,
                         taux_conformite=taux_conformite,
                         risques_faibles=risques_faibles,
                         risques_moyens=risques_moyens,
                         risques_eleves=risques_eleves,
                         risques_critiques_count=len(risques_critiques_list))

@app.route('/export/dashboard')
@login_required
def export_dashboard():
    """Export des données du dashboard en PDF"""
    try:
        from weasyprint import HTML
        import tempfile
        import os
        from datetime import datetime  # ← AJOUTER CET IMPORT
        
        # Récupérer les données du dashboard
        total_risques = Risque.query.count()
        total_kri = KRI.query.count()
        total_processus = Processus.query.count()
        veilles_actives = VeilleReglementaire.query.filter_by(statut='en_vigueur').count()
        
        # Calcul des risques par niveau
        risques_faibles = 0
        risques_moyens = 0
        risques_eleves = 0
        risques_critiques_count = 0
        
        for risque in Risque.query.all():
            derniere_eval = EvaluationRisque.query.filter_by(
                risque_id=risque.id
            ).order_by(EvaluationRisque.created_at.desc()).first()
            
            if derniere_eval:
                if derniere_eval.niveau_risque == 'Faible':
                    risques_faibles += 1
                elif derniere_eval.niveau_risque == 'Moyen':
                    risques_moyens += 1
                elif derniere_eval.niveau_risque == 'Élevé':
                    risques_eleves += 1
                elif derniere_eval.niveau_risque == 'Critique':
                    risques_critiques_count += 1
        
        # Générer le HTML pour l'export
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Tableau de Bord - Export</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ text-align: center; border-bottom: 2px solid #333; padding-bottom: 10px; margin-bottom: 20px; }}
                .stats {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; margin-bottom: 30px; }}
                .stat-card {{ border: 1px solid #ddd; padding: 15px; border-radius: 5px; background: #f8f9fa; }}
                .chart-section {{ margin: 20px 0; }}
                .risk-levels {{ display: flex; justify-content: space-between; margin-top: 20px; }}
                .risk-level {{ text-align: center; padding: 15px; border-radius: 8px; flex: 1; margin: 0 5px; }}
                .critical {{ background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }}
                .high {{ background-color: #ffe5d0; color: #856404; border: 1px solid #ffeaa7; }}
                .medium {{ background-color: #fff3cd; color: #856404; border: 1px solid #ffeaa7; }}
                .low {{ background-color: #d1ecf1; color: #0c5460; border: 1px solid #bee5eb; }}
                .stat-card h3 {{ margin-top: 0; color: #495057; }}
                .stat-card p {{ margin-bottom: 0; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1 style="color: #2c3e50; margin-bottom: 10px;">Tableau de Bord - Contrôle Interne</h1>
                <p style="color: #6c757d;">Export généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}</p>
            </div>
            
            <div class="stats">
                <div class="stat-card">
                    <h3>Total Risques</h3>
                    <p style="font-size: 24px; font-weight: bold; color: #007bff;">{total_risques}</p>
                </div>
                <div class="stat-card">
                    <h3>KRI Actifs</h3>
                    <p style="font-size: 24px; font-weight: bold; color: #28a745;">{total_kri}</p>
                </div>
                <div class="stat-card">
                    <h3>Processus</h3>
                    <p style="font-size: 24px; font-weight: bold; color: #17a2b8;">{total_processus}</p>
                </div>
                <div class="stat-card">
                    <h3>Veilles Actives</h3>
                    <p style="font-size: 24px; font-weight: bold; color: #ffc107;">{veilles_actives}</p>
                </div>
            </div>
            
            <div class="chart-section">
                <h2 style="color: #2c3e50; border-bottom: 1px solid #dee2e6; padding-bottom: 10px;">Répartition des Risques</h2>
                <div class="risk-levels">
                    <div class="risk-level low">
                        <h3>Faible</h3>
                        <p style="font-size: 24px; font-weight: bold; margin: 10px 0;">{risques_faibles}</p>
                    </div>
                    <div class="risk-level medium">
                        <h3>Moyen</h3>
                        <p style="font-size: 24px; font-weight: bold; margin: 10px 0;">{risques_moyens}</p>
                    </div>
                    <div class="risk-level high">
                        <h3>Élevé</h3>
                        <p style="font-size: 24px; font-weight: bold; margin: 10px 0;">{risques_eleves}</p>
                    </div>
                    <div class="risk-level critical">
                        <h3>Critique</h3>
                        <p style="font-size: 24px; font-weight: bold; margin: 10px 0;">{risques_critiques_count}</p>
                    </div>
                </div>
            </div>

            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #dee2e6;">
                <p style="color: #6c757d; font-size: 12px; text-align: center;">
                    Système de Management Intégré - Généré automatiquement
                </p>
            </div>
        </body>
        </html>
        """
        
        # Créer un fichier temporaire pour le PDF
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            HTML(string=html_content).write_pdf(f.name)
            
            # Lire le fichier PDF
            with open(f.name, 'rb') as pdf_file:
                pdf_data = pdf_file.read()
            
            # Supprimer le fichier temporaire
            os.unlink(f.name)
        
        # Retourner le PDF
        from flask import Response
        response = Response(pdf_data, mimetype='application/pdf')
        response.headers['Content-Disposition'] = f'attachment; filename=dashboard_export_{datetime.now().strftime("%Y%m%d_%H%M")}.pdf'
        return response
        
    except ImportError:
        # Fallback vers l'export CSV si WeasyPrint n'est pas installé
        return export_dashboard_csv()
    except Exception as e:
        flash(f'Erreur lors de l\'export: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

def export_dashboard_csv():
    """Export de secours en CSV si WeasyPrint n'est pas disponible"""
    try:
        import csv
        from io import StringIO
        from flask import Response
        from datetime import datetime
        
        # Récupérer les mêmes données
        total_risques = Risque.query.count()
        total_kri = KRI.query.count()
        total_processus = Processus.query.count()
        veilles_actives = VeilleReglementaire.query.filter_by(statut='en_vigueur').count()
        
        # Calcul des risques par niveau
        risques_faibles = 0
        risques_moyens = 0
        risques_eleves = 0
        risques_critiques_count = 0
        
        for risque in Risque.query.all():
            derniere_eval = EvaluationRisque.query.filter_by(
                risque_id=risque.id
            ).order_by(EvaluationRisque.created_at.desc()).first()
            
            if derniere_eval:
                if derniere_eval.niveau_risque == 'Faible':
                    risques_faibles += 1
                elif derniere_eval.niveau_risque == 'Moyen':
                    risques_moyens += 1
                elif derniere_eval.niveau_risque == 'Élevé':
                    risques_eleves += 1
                elif derniere_eval.niveau_risque == 'Critique':
                    risques_critiques_count += 1
        
        # Créer un fichier CSV en mémoire
        output = StringIO()
        writer = csv.writer(output)
        
        # En-têtes
        writer.writerow(['TABLEAU DE BORD - CONTRÔLE INTERNE'])
        writer.writerow(['Export généré le', datetime.now().strftime('%d/%m/%Y à %H:%M')])
        writer.writerow([])
        
        # Statistiques principales
        writer.writerow(['STATISTIQUES PRINCIPALES'])
        writer.writerow(['Total Risques', total_risques])
        writer.writerow(['KRI Actifs', total_kri])
        writer.writerow(['Processus', total_processus])
        writer.writerow(['Veilles Actives', veilles_actives])
        writer.writerow([])
        
        # Répartition des risques
        writer.writerow(['RÉPARTITION DES RISQUES'])
        writer.writerow(['Niveau', 'Nombre'])
        writer.writerow(['Faible', risques_faibles])
        writer.writerow(['Moyen', risques_moyens])
        writer.writerow(['Élevé', risques_eleves])
        writer.writerow(['Critique', risques_critiques_count])
        writer.writerow([])
        writer.writerow(['Total', risques_faibles + risques_moyens + risques_eleves + risques_critiques_count])
        
        # Préparer la réponse
        output.seek(0)
        response = Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename=dashboard_export_{datetime.now().strftime("%Y%m%d_%H%M")}.csv'
            }
        )
        
        return response
        
    except Exception as e:
        flash(f'Erreur lors de l\'export CSV: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


# Module Cartographie des Risques
@app.route('/cartographie')
@login_required
def liste_cartographies():
    cartographies = Cartographie.query.all()
    return render_template('cartographie/liste.html', cartographies=cartographies)

@app.route('/risque/choisir-cartographie')
@login_required
def choisir_cartographie_risque():
    """Page pour choisir une cartographie avant de créer un risque"""
    cartographies = Cartographie.query.all()
    
    if not cartographies:
        flash('Aucune cartographie disponible. Veuillez d\'abord créer une cartographie.', 'warning')
        return redirect(url_for('nouvelle_cartographie'))
    
    if len(cartographies) == 1:
        # Si une seule cartographie, rediriger directement
        return redirect(url_for('nouveau_risque', cartographie_id=cartographies[0].id))
    
    return render_template('cartographie/choisir_cartographie.html', cartographies=cartographies)

@app.route('/risque/nouveau-sans-cartographie', methods=['GET', 'POST'])
@login_required
def nouveau_risque_sans_cartographie():
    """Créer un risque sans cartographie spécifique (utilise la première disponible)"""
    cartographies = Cartographie.query.all()
    
    if not cartographies:
        flash('Aucune cartographie disponible. Veuillez d\'abord créer une cartographie.', 'error')
        return redirect(url_for('nouvelle_cartographie'))
    
    # Utiliser la première cartographie disponible
    cartographie_id = cartographies[0].id
    
    return redirect(url_for('nouveau_risque', cartographie_id=cartographie_id))


@app.route('/cartographie/nouvelle', methods=['GET', 'POST'])
@login_required
def nouvelle_cartographie():
    form = CartographieForm()
    
    # Utiliser des valeurs numériques pour les choix
    directions = [(d.id, d.nom) for d in Direction.query.all()]
    form.direction_id.choices = [(0, 'Sélectionnez une direction')] + directions
    form.service_id.choices = [(0, 'Sélectionnez un service')]
    
    if form.validate_on_submit():
        type_cartographie = request.form.get('type_cartographie', 'direction')
        
        # Gérer les valeurs 0 comme None
        direction_id = form.direction_id.data if form.direction_id.data and form.direction_id.data != 0 else None
        service_id = form.service_id.data if type_cartographie == 'service' and form.service_id.data and form.service_id.data != 0 else None
        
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
    
    # Récupérer toutes les évaluations des risques de cette cartographie
    evaluations = []
    for risque in cartographie.risques:
        if risque.evaluations:
            derniere_evaluation = max(risque.evaluations, key=lambda x: x.created_at)
            evaluations.append(derniere_evaluation)
    
    # Générer les matrices
    matrice_classique = generer_matrice_risques(evaluations, 'classique')
    matrice_criticite = generer_matrice_risques(evaluations, 'criticite')
    matrice_priorisation = generer_matrice_risques(evaluations, 'priorisation')
    
    # Générer une matrice par défaut avec le premier risque en surbrillance (si existant)
    risque_surbrillance = None
    if cartographie.risques:
        risque_surbrillance = cartographie.risques[0]
        matrice_surbrillance = generer_matrice_risque_specifique(evaluations, risque_surbrillance)
    else:
        matrice_surbrillance = generer_matrice_risque_specifique(evaluations)
    
    tableau_bordeaux = generer_tableau_bordeaux(cartographie.risques)
    
    return render_template('cartographie/detail.html',
                         cartographie=cartographie,
                         matrice_classique=matrice_classique,
                         matrice_criticite=matrice_criticite,
                         matrice_priorisation=matrice_priorisation,
                         matrice_surbrillance=matrice_surbrillance,
                         tableau_bordeaux=tableau_bordeaux)

@app.route('/risque/nouveau/<int:cartographie_id>', methods=['GET', 'POST'])
@login_required
def nouveau_risque(cartographie_id):
    cartographie = Cartographie.query.get_or_404(cartographie_id)
    form = RisqueForm()
    
    if form.validate_on_submit():
        # Générer une référence automatique
        dernier_risque = Risque.query.order_by(Risque.id.desc()).first()
        nouvelle_ref = f"RISQ-{(dernier_risque.id + 1) if dernier_risque else 1:04d}"
        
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
    
    return render_template('cartographie/risque_form.html', form=form, cartographie=cartographie)

@app.route('/cartographie/<int:cartographie_id>/risque/<int:risque_id>/matrice')
@login_required
def matrice_risque_specifique(cartographie_id, risque_id):
    cartographie = Cartographie.query.get_or_404(cartographie_id)
    risque_cible = Risque.query.get_or_404(risque_id)
    
    # Vérifier que le risque appartient à la cartographie
    if risque_cible.cartographie_id != cartographie_id:
        flash('Ce risque ne fait pas partie de cette cartographie', 'error')
        return redirect(url_for('detail_cartographie', id=cartographie_id))
    
    # Récupérer toutes les évaluations
    evaluations = []
    for risque in cartographie.risques:
        if risque.evaluations:
            derniere_evaluation = max(risque.evaluations, key=lambda x: x.created_at)
            evaluations.append(derniere_evaluation)
    
    # Générer la matrice avec le risque en surbrillance
    matrice_surbrillance = generer_matrice_risque_specifique(evaluations, risque_cible)
    
    return render_template('cartographie/matrice_risque.html',
                         cartographie=cartographie,
                         risque_cible=risque_cible,
                         matrice_surbrillance=matrice_surbrillance)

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

@app.route('/kri/creer-depuis-liste', methods=['POST'])
@login_required
def creer_kri_depuis_liste():
    """Créer un KRI depuis la liste des KRI (sans risque_id dans l'URL)"""
    risque_id = request.form.get('risque_id')
    nom = request.form.get('nom')
    description = request.form.get('description')
    unite_mesure = request.form.get('unite_mesure')
    frequence_mesure = request.form.get('frequence_mesure')
    seuil_alerte = request.form.get('seuil_alerte')
    seuil_critique = request.form.get('seuil_critique')
    responsable_mesure_id = request.form.get('responsable_mesure_id')
    
    # Validation
    if not risque_id:
        flash('Veuillez sélectionner un risque', 'error')
        return redirect(url_for('liste_kri'))
    
    if not nom:
        flash('Veuillez saisir un nom pour le KRI', 'error')
        return redirect(url_for('liste_kri'))
    
    # Vérifier si le risque existe
    risque = Risque.query.get(int(risque_id))
    if not risque:
        flash('Risque non trouvé', 'error')
        return redirect(url_for('liste_kri'))
    
    # Vérifier si un KRI existe déjà pour ce risque
    kri_existant = KRI.query.filter_by(risque_id=risque_id).first()
    if kri_existant:
        flash(f'Un KRI existe déjà pour le risque {risque.reference}', 'error')
        return redirect(url_for('liste_kri'))
    
    # Créer le KRI
    kri = KRI(
        risque_id=int(risque_id),
        nom=nom,
        description=description,
        unite_mesure=unite_mesure,
        frequence_mesure=frequence_mesure,
        seuil_alerte=float(seuil_alerte) if seuil_alerte else None,
        seuil_critique=float(seuil_critique) if seuil_critique else None,
        responsable_mesure_id=int(responsable_mesure_id) if responsable_mesure_id else None
    )
    
    db.session.add(kri)
    db.session.commit()
    flash(f'KRI "{nom}" créé avec succès pour le risque {risque.reference}', 'success')
    return redirect(url_for('liste_kri'))

@app.route('/kri', methods=['GET', 'POST'])
@login_required
def liste_kri():
    if request.method == 'POST':
        # Gérer la création de KRI depuis le formulaire modal
        return creer_kri_depuis_liste()
    
    # Méthode GET - afficher la liste des KRI
    kris = KRI.query.all()
    
    # Récupérer les risques qui n'ont pas encore de KRI
    risques_avec_kri = [k.risque_id for k in kris if k.risque_id]
    risques_sans_kri = Risque.query.filter(~Risque.id.in_(risques_avec_kri)).all() if risques_avec_kri else Risque.query.all()
    
    # Récupérer les utilisateurs pour le select responsable
    users = User.query.all()
    
    # Calcul des tendances
    for kri in kris:
        kri.tendance = calculer_tendance_kri(kri.mesures)
    
    return render_template('kri/liste.html', 
                         kris=kris, 
                         risques_sans_kri=risques_sans_kri,
                         users=users)  # ← Ajouter users ici

@app.route('/kri/nouveau/<int:risque_id>', methods=['GET', 'POST'])
@login_required
def nouveau_kri(risque_id):
    form = KRIForm()
    form.responsable_mesure_id.choices = [('', 'Sélectionnez un responsable')] + [(u.id, u.username) for u in User.query.all()]
    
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
            responsable_mesure_id=form.responsable_mesure_id.data if form.responsable_mesure_id.data else None
        )
        db.session.add(kri)
        db.session.commit()
        flash('KRI créé avec succès', 'success')
        return redirect(url_for('liste_kri'))
    
    return render_template('kri/form.html', form=form, risque_id=risque_id)

@app.route('/kri/ajouter-mesure/<int:kri_id>', methods=['POST'])
@login_required
def ajouter_mesure_kri(kri_id):
    kri = KRI.query.get_or_404(kri_id)
    
    mesure = MesureKRI(
        kri_id=kri_id,
        valeur=float(request.form['valeur']),
        date_mesure=datetime.now(),
        commentaire=request.form.get('commentaire', ''),
        created_by=current_user.id
    )
    
    db.session.add(mesure)
    db.session.commit()
    flash('Mesure ajoutée avec succès', 'success')
    return redirect(url_for('liste_kri'))
# Routes pour le module Processus
@app.route('/processus')
@login_required
def liste_processus():
    processus = Processus.query.all()
    return render_template('process/liste.html', processus=processus)

@app.route('/processus/nouveau', methods=['GET', 'POST'])
@login_required
def nouveau_processus():
    form = ProcessusForm()
    
    # Préparer les choix pour les selects
    form.direction_id.choices = [(0, 'Sélectionnez une direction')] + [(d.id, d.nom) for d in Direction.query.all()]
    form.service_id.choices = [(0, 'Sélectionnez un service')]
    form.responsable_id.choices = [(0, 'Sélectionnez un responsable')] + [(u.id, u.username) for u in User.query.all()]
    
    if form.validate_on_submit():
        # Gérer les valeurs 0 comme None
        direction_id = form.direction_id.data if form.direction_id.data and form.direction_id.data != 0 else None
        service_id = form.service_id.data if form.service_id.data and form.service_id.data != 0 else None
        responsable_id = form.responsable_id.data if form.responsable_id.data and form.responsable_id.data != 0 else None
        
        # Créer le processus
        processus = Processus(
            nom=form.nom.data,
            description=form.description.data,
            direction_id=direction_id,
            service_id=service_id,
            responsable_id=responsable_id,
            version=form.version.data or '1.0',
            statut=form.statut.data
        )
        
        db.session.add(processus)
        db.session.commit()
        flash('Processus créé avec succès', 'success')
        return redirect(url_for('liste_processus'))
    
    return render_template('process/form.html', form=form)

@app.route('/processus/<int:id>')
@login_required
def detail_processus(id):
    processus = Processus.query.get_or_404(id)
    users = User.query.all()
    return render_template('process/detail.html', processus=processus, users=users)

@app.route('/processus/<int:id>/editer', methods=['GET', 'POST'])
@login_required
def editer_processus(id):
    processus = Processus.query.get_or_404(id)
    form = ProcessusForm(obj=processus)
    
    # Préparer les choix pour les selects
    form.direction_id.choices = [(0, 'Sélectionnez une direction')] + [(d.id, d.nom) for d in Direction.query.all()]
    form.service_id.choices = [(0, 'Sélectionnez un service')]
    form.responsable_id.choices = [(0, 'Sélectionnez un responsable')] + [(u.id, u.username) for u in User.query.all()]
    
    if form.validate_on_submit():
        # Gérer les valeurs 0 comme None
        direction_id = form.direction_id.data if form.direction_id.data and form.direction_id.data != 0 else None
        service_id = form.service_id.data if form.service_id.data and form.service_id.data != 0 else None
        responsable_id = form.responsable_id.data if form.responsable_id.data and form.responsable_id.data != 0 else None
        
        # Mettre à jour le processus
        processus.nom = form.nom.data
        processus.description = form.description.data
        processus.direction_id = direction_id
        processus.service_id = service_id
        processus.responsable_id = responsable_id
        processus.version = form.version.data or processus.version
        processus.statut = form.statut.data
        processus.updated_at = datetime.now()
        
        db.session.commit()
        flash('Processus modifié avec succès', 'success')
        return redirect(url_for('detail_processus', id=processus.id))
    
    # Pré-remplir les valeurs existantes
    if processus.direction_id:
        form.direction_id.data = processus.direction_id
    if processus.service_id:
        form.service_id.data = processus.service_id
    if processus.responsable_id:
        form.responsable_id.data = processus.responsable_id
    
    return render_template('process/form.html', form=form, processus=processus, action='editer')

@app.route('/processus/<int:id>/organigramme')
@login_required
def organigramme_processus(id):
    processus = Processus.query.get_or_404(id)
    return render_template('process/organigramme.html', processus=processus)

@app.route('/processus/<int:id>/supprimer', methods=['POST'])
@login_required
def supprimer_processus(id):
    processus = Processus.query.get_or_404(id)
    
    # Vérifier s'il y a des dépendances
    if processus.etapes:
        flash('Impossible de supprimer ce processus car il contient des étapes', 'error')
        return redirect(url_for('detail_processus', id=id))
    
    # Vérifier s'il est référencé dans des risques
    risques_associes = Risque.query.filter_by(processus_concerne=processus.nom).count()
    if risques_associes > 0:
        flash(f'Impossible de supprimer ce processus car il est référencé dans {risques_associes} risque(s)', 'error')
        return redirect(url_for('detail_processus', id=id))
    
    db.session.delete(processus)
    db.session.commit()
    flash('Processus supprimé avec succès', 'success')
    return redirect(url_for('liste_processus'))

@app.route('/processus/<int:id>/dupliquer')
@login_required
def dupliquer_processus(id):
    processus_original = Processus.query.get_or_404(id)
    
    # Créer une copie du processus
    nouveau_processus = Processus(
        nom=f"{processus_original.nom} (Copie)",
        description=processus_original.description,
        direction_id=processus_original.direction_id,
        service_id=processus_original.service_id,
        responsable_id=processus_original.responsable_id,
        version=processus_original.version,
        statut='developpement'  # Mettre en développement par défaut
    )
    
    db.session.add(nouveau_processus)
    db.session.flush()  # Pour obtenir l'ID
    
    # Copier les étapes si elles existent
    for etape_originale in processus_original.etapes:
        nouvelle_etape = EtapeProcessus(
            processus_id=nouveau_processus.id,
            ordre=etape_originale.ordre,
            nom=etape_originale.nom,
            description=etape_originale.description,
            responsable_id=etape_originale.responsable_id,
            duree_estimee=etape_originale.duree_estimee,
            inputs=etape_originale.inputs,
            outputs=etape_originale.outputs
        )
        db.session.add(nouvelle_etape)
    
    db.session.commit()
    flash('Processus dupliqué avec succès', 'success')
    return redirect(url_for('detail_processus', id=nouveau_processus.id))

# Routes pour les étapes de processus
@app.route('/processus/<int:processus_id>/etape/ajouter', methods=['POST'])
@login_required
def ajouter_etape(processus_id):
    processus = Processus.query.get_or_404(processus_id)
    
    # Valider l'ordre
    ordre = int(request.form['ordre'])
    etape_existante = EtapeProcessus.query.filter_by(processus_id=processus_id, ordre=ordre).first()
    if etape_existante:
        flash('Une étape avec cet ordre existe déjà', 'error')
        return redirect(url_for('detail_processus', id=processus_id))
    
    etape = EtapeProcessus(
        processus_id=processus_id,
        ordre=ordre,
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
    
    # Vérifier si l'ordre a changé et s'il est disponible
    nouvel_ordre = int(request.form['ordre'])
    if nouvel_ordre != etape.ordre:
        ordre_existant = EtapeProcessus.query.filter_by(
            processus_id=etape.processus_id, 
            ordre=nouvel_ordre
        ).first()
        if ordre_existant and ordre_existant.id != etape.id:
            flash('Une étape avec cet ordre existe déjà', 'error')
            return redirect(url_for('detail_processus', id=etape.processus_id))
    
    etape.ordre = nouvel_ordre
    etape.nom = request.form['nom']
    etape.description = request.form.get('description')
    etape.responsable_id = request.form.get('responsable_id') or None
    etape.duree_estimee = request.form.get('duree_estimee')
    etape.inputs = request.form.get('inputs')
    etape.outputs = request.form.get('outputs')
    
    db.session.commit()
    flash('Étape modifiée avec succès', 'success')
    return redirect(url_for('detail_processus', id=etape.processus_id))

@app.route('/etape/<int:id>/supprimer', methods=['POST'])
@login_required
def supprimer_etape(id):
    etape = EtapeProcessus.query.get_or_404(id)
    processus_id = etape.processus_id
    
    db.session.delete(etape)
    db.session.commit()
    flash('Étape supprimée avec succès', 'success')
    return redirect(url_for('detail_processus', id=processus_id))

@app.route('/api/processus/<int:processus_id>/etapes')
@login_required
def api_etapes_processus(processus_id):
    etapes = EtapeProcessus.query.filter_by(processus_id=processus_id).order_by(EtapeProcessus.ordre).all()
    return jsonify([{
        'id': e.id,
        'ordre': e.ordre,
        'nom': e.nom,
        'description': e.description,
        'responsable': e.responsable.username if e.responsable else None,
        'duree_estimee': e.duree_estimee,
        'inputs': e.inputs,
        'outputs': e.outputs
    } for e in etapes])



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
    
    # Récupérer les veilles récentes pour le panneau latéral
    recent_veilles = VeilleReglementaire.query.order_by(
        VeilleReglementaire.created_at.desc()
    ).limit(5).all()
    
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
    
    return render_template('veille/form.html', 
                         form=form, 
                         recent_veilles=recent_veilles)

@app.route('/veille/ajouter-action/<int:veille_id>', methods=['POST'])
@login_required
def ajouter_action_conformite(veille_id):
    veille = VeilleReglementaire.query.get_or_404(veille_id)
    
    action = ActionConformite(
        veille_id=veille_id,
        description=request.form['description'],
        responsable_id=int(request.form['responsable_id']),
        date_echeance=datetime.strptime(request.form['date_echeance'], '%Y-%m-%d').date(),
        statut='a_faire'
    )
    
    db.session.add(action)
    db.session.commit()
    flash('Action de conformité ajoutée avec succès', 'success')
    return redirect(url_for('veille_reglementaire'))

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

# Routes pour l'administration
@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    stats = {
        'total_users': User.query.count(),
        'total_directions': Direction.query.count(),
        'total_services': Service.query.count(),
        'total_risques': Risque.query.count()
    }
    
    return render_template('admin/dashboard.html', stats=stats)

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

@app.route('/admin/directions')
@login_required
def admin_directions():
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    directions = Direction.query.all()
    users = User.query.all()
    total_services = Service.query.count()
    total_cartographies = Cartographie.query.count()
    
    return render_template('admin/directions.html', 
                         directions=directions, 
                         users=users,
                         total_services=total_services,
                         total_cartographies=total_cartographies)

@app.route('/admin/direction/nouvelle', methods=['GET', 'POST'])
@login_required
def nouvelle_direction():
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    form = DirectionForm()
    # Utiliser des valeurs numériques pour les choix
    form.responsable_id.choices = [(0, 'Sélectionnez un responsable')] + [(u.id, u.username) for u in User.query.all()]
    
    if form.validate_on_submit():
        # Gérer la valeur 0 comme None
        responsable_id = form.responsable_id.data if form.responsable_id.data and form.responsable_id.data != 0 else None
        
        direction = Direction(
            nom=form.nom.data,
            description=form.description.data,
            responsable_id=responsable_id
        )
        db.session.add(direction)
        db.session.commit()
        flash('Direction créée avec succès', 'success')
        return redirect(url_for('admin_directions'))
    
    return render_template('admin/direction_form.html', form=form)


@app.route('/admin/direction/<int:direction_id>/modifier', methods=['POST'])
@login_required
def modifier_direction(direction_id):
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    direction = Direction.query.get_or_404(direction_id)
    direction.nom = request.form['nom']
    direction.description = request.form['description']
    direction.responsable_id = request.form['responsable_id'] if request.form['responsable_id'] else None
    
    db.session.commit()
    flash('Direction modifiée avec succès', 'success')
    return redirect(url_for('admin_directions'))

@app.route('/admin/service/nouveau/<int:direction_id>', methods=['GET', 'POST'])
@login_required
def nouveau_service(direction_id):
    if current_user.role != 'admin':
        flash('Accès non autorisé', 'error')
        return redirect(url_for('dashboard'))
    
    direction = Direction.query.get_or_404(direction_id)
    form = ServiceForm()
    form.direction_id.choices = [(d.id, d.nom) for d in Direction.query.all()]
    form.responsable_id.choices = [(0, 'Sélectionnez un responsable')] + [(u.id, u.username) for u in User.query.all()]
    
    # Pré-sélectionner la direction
    form.direction_id.data = direction_id
    
    if form.validate_on_submit():
        # Gérer la valeur 0 comme None
        responsable_id = form.responsable_id.data if form.responsable_id.data and form.responsable_id.data != 0 else None
        
        service = Service(
            nom=form.nom.data,
            description=form.description.data,
            direction_id=form.direction_id.data,
            responsable_id=responsable_id
        )
        db.session.add(service)
        db.session.commit()
        flash('Service créé avec succès', 'success')
        return redirect(url_for('admin_directions'))
    
    return render_template('admin/service_form.html', form=form, direction=direction)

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

@app.route('/risque/<int:id>')
@login_required
def detail_risque(id):
    risque = Risque.query.get_or_404(id)
    return render_template('cartographie/risque_detail.html', risque=risque)

# Export des données
@app.route('/export/risques')
@login_required
def export_risques():
    risques = Risque.query.all()
    data = []
    
    for risque in risques:
        derniere_eval = EvaluationRisque.query.filter_by(
            risque_id=risque.id, 
            statut='valide'
        ).order_by(EvaluationRisque.created_at.desc()).first()
        
        data.append({
            'reference': risque.reference,
            'intitule': risque.intitule,
            'categorie': risque.categorie,
            'impact': derniere_eval.impact if derniere_eval else None,
            'probabilite': derniere_eval.probabilite if derniere_eval else None,
            'niveau_risque': derniere_eval.niveau_risque if derniere_eval else 'Non évalué',
            'cartographie': risque.cartographie.nom
        })
    
    return jsonify(data)

# Ajoutez après les autres routes
# Module Audit
@app.route('/audits')
def liste_audits():
    audits = Audit.query.all()
    return render_template('audits.html', audits=audits)

@app.route('/audit/nouveau', methods=['GET', 'POST'])
@login_required
def nouvel_audit():
    form = AuditForm()
    
    # Préparer les choix pour les selects
    form.processus_id.choices = [(0, 'Sélectionnez un processus')] + [(p.id, p.nom) for p in Processus.query.all()]
    form.responsable_id.choices = [(0, 'Sélectionnez un responsable')] + [(u.id, u.username) for u in User.query.all()]
    
    if form.validate_on_submit():
        # Générer référence automatique
        dernier_audit = Audit.query.order_by(Audit.id.desc()).first()
        nouvelle_ref = f"AUD-{(dernier_audit.id + 1) if dernier_audit else 1:04d}"
        
        # Gérer les valeurs 0 comme None
        processus_id = form.processus_id.data if form.processus_id.data and form.processus_id.data != 0 else None
        responsable_id = form.responsable_id.data if form.responsable_id.data and form.responsable_id.data != 0 else None
        
        audit = Audit(
            reference=nouvelle_ref,
            titre=form.titre.data,
            description=form.description.data,
            type_audit=form.type_audit.data,
            processus_id=processus_id,
            responsable_id=responsable_id,
            date_debut_prevue=form.date_debut_prevue.data,
            date_fin_prevue=form.date_fin_prevue.data,
            portee=form.portee.data,
            objectifs=form.objectifs.data,
            criteres=form.criteres.data,
            created_by=current_user.id
        )
        
        db.session.add(audit)
        db.session.commit()
        flash('Audit créé avec succès', 'success')
        return redirect(url_for('liste_audits'))
    
    return render_template('audit/form.html', form=form)

@app.route('/audit/ajouter', methods=['POST'])
def ajouter_audit():
    nouveau = Audit(
        reference='REF001',
        titre='Audit Qualité',
        description='Description de l’audit',
        type_audit='interne'
    )
    db.session.add(nouveau)
    db.session.commit()
    return "Audit ajouté !"

@app.route('/audit/<int:id>')
@login_required
def detail_audit(id):
    audit = Audit.query.get_or_404(id)
    users = User.query.all()
    return render_template('audit/detail.html', audit=audit, users=users)

@app.route('/audit/<int:audit_id>/constatation/nouvelle', methods=['POST'])
@login_required
def nouvelle_constatation(audit_id):
    audit = Audit.query.get_or_404(audit_id)
    
    # Générer référence automatique
    dernier_constat = Constatation.query.filter_by(audit_id=audit_id).order_by(Constatation.id.desc()).first()
    nouvelle_ref = f"CON-{(dernier_constat.id + 1) if dernier_constat else 1:03d}"
    
    constatation = Constatation(
        reference=nouvelle_ref,
        description=request.form['description'],
        type_constatation=request.form['type_constatation'],
        gravite=request.form.get('gravite'),
        processus_concerne=request.form.get('processus_concerne'),
        cause_racine=request.form.get('cause_racine'),
        preuves=request.form.get('preuves'),
        audit_id=audit_id,
        risque_id=request.form.get('risque_id') if request.form.get('risque_id') else None,
        created_by=current_user.id
    )
    
    db.session.add(constatation)
    db.session.commit()
    flash('Constatation ajoutée avec succès', 'success')
    return redirect(url_for('detail_audit', id=audit_id))

@app.route('/audit/<int:audit_id>/recommandation/nouvelle', methods=['POST'])
@login_required
def nouvelle_recommandation(audit_id):
    audit = Audit.query.get_or_404(audit_id)
    
    recommandation = Recommandation(
        description=request.form['description'],
        type_recommandation=request.form['type_recommandation'],
        delai_mise_en_oeuvre=request.form.get('delai_mise_en_oeuvre'),
        date_echeance=datetime.strptime(request.form['date_echeance'], '%Y-%m-%d').date() if request.form.get('date_echeance') else None,
        audit_id=audit_id,
        constatation_id=request.form.get('constatation_id') if request.form.get('constatation_id') else None,
        responsable_id=request.form.get('responsable_id') if request.form.get('responsable_id') else None,
        created_by=current_user.id
    )
    
    db.session.add(recommandation)
    db.session.commit()
    flash('Recommandation ajoutée avec succès', 'success')
    return redirect(url_for('detail_audit', id=audit_id))

@app.route('/audit/<int:audit_id>/plan-action/nouveau', methods=['POST'])
@login_required
def nouveau_plan_action(audit_id):
    audit = Audit.query.get_or_404(audit_id)
    
    plan_action = PlanAction(
        nom=request.form['nom'],
        description=request.form.get('description'),
        date_debut=datetime.strptime(request.form['date_debut'], '%Y-%m-%d').date() if request.form.get('date_debut') else None,
        date_fin_prevue=datetime.strptime(request.form['date_fin_prevue'], '%Y-%m-%d').date() if request.form.get('date_fin_prevue') else None,
        audit_id=audit_id,
        responsable_id=request.form.get('responsable_id') if request.form.get('responsable_id') else None,
        created_by=current_user.id
    )
    
    db.session.add(plan_action)
    db.session.commit()
    flash('Plan d\'action créé avec succès', 'success')
    return redirect(url_for('detail_audit', id=audit_id))

@app.route('/rapports_audit')
@login_required
def rapports_audit():
    """Page des rapports d'audit"""
    audits = Audit.query.all()
    
    # Statistiques pour les rapports
    constatations_total = sum(len(audit.constatations) for audit in audits)
    recommandations_total = sum(len(audit.recommandations) for audit in audits)
    
    # Données pour les graphiques - avec des valeurs par défaut sécurisées
    types_audit_data = {}
    for audit_type in ['interne', 'externe', 'qualite', 'conformite', 'securite', 'financier']:
        types_audit_data[audit_type] = Audit.query.filter_by(type_audit=audit_type).count()
    
    types_audit = {
        'labels': ['Interne', 'Externe', 'Qualité', 'Conformité', 'Sécurité', 'Financier'],
        'data': [
            types_audit_data['interne'],
            types_audit_data['externe'], 
            types_audit_data['qualite'],
            types_audit_data['conformite'],
            types_audit_data['securite'],
            types_audit_data['financier']
        ]
    }
    
    # Données d'évolution (exemple sécurisé)
    evolution_audits = {
        'labels': ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun'],
        'data': [3, 5, 2, 8, 4, 6]  # Données simulées sécurisées
    }
    
    return render_template('rapports_audit.html',
                         audits=audits,
                         constatations_total=constatations_total,
                         recommandations_total=recommandations_total,
                         types_audit=types_audit,
                         evolution_audits=evolution_audits)

@app.route('/plans_action', endpoint='plans_action_audit')
def nouveau_plan_action():
    # logiques de la route
    return render_template('plans_action.html')

@app.route('/api/risques/processus/<int:processus_id>')
@login_required
def api_risques_par_processus(processus_id):
    processus = Processus.query.get_or_404(processus_id)
    risques = Risque.query.filter(Risque.processus_concerne.ilike(f"%{processus.nom}%")).all()
    return jsonify([{'id': r.id, 'reference': r.reference, 'intitule': r.intitule} for r in risques])

# Route pour la page d'accueil publique
@app.route('/accueil')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
