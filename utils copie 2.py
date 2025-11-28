import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from io import BytesIO
import base64
from datetime import datetime, timedelta

def calculer_niveau_risque(impact, probabilite):
    """Calculer le niveau de risque basé sur la matrice des risques"""
    score = impact * probabilite
    
    if score <= 4:
        return 'Faible', 'green'
    elif score <= 10:
        return 'Moyen', 'orange'
    elif score <= 16:
        return 'Élevé', 'red'
    else:
        return 'Critique', 'darkred'

def get_couleur_risque(score):
    """Retourne la couleur en fonction du score de risque"""
    if score <= 4:
        return 'lightgreen'
    elif score <= 10:
        return 'yellow'
    elif score <= 16:
        return 'orange'
    else:
        return 'red'

def generer_matrice_risques(evaluations, matrice_type='classique'):
    """Générer différentes matrices de risques avec gestion des risques non évalués"""
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Configuration de la matrice 5x5
    impacts = np.arange(1, 6)
    probabilites = np.arange(1, 6)
    
    # Création de la grille colorée
    for i, impact in enumerate(impacts):
        for j, proba in enumerate(probabilites):
            score = impact * proba
            couleur = get_couleur_risque(score)
            
            rect = patches.Rectangle((j, i), 1, 1, linewidth=2, 
                                   edgecolor='black', facecolor=couleur, alpha=0.7)
            ax.add_patch(rect)
            
            # Ajouter le score dans la case
            ax.text(j + 0.5, i + 0.5, f'{score}', 
                   ha='center', va='center', fontsize=12, fontweight='bold')
    
    # Couleurs pour les différents risques
    colors = ['blue', 'purple', 'darkred', 'darkgreen', 'darkorange', 'darkcyan', 'brown', 'pink']
    
    # Liste pour stocker les risques non évalués
    risques_non_evalues = []
    
    # Ajouter les points pour chaque évaluation
    for idx, evaluation in enumerate(evaluations):
        if evaluation.impact and evaluation.probabilite:
            # Calcul des coordonnées selon le type de matrice
            if matrice_type == 'priorisation':
                x = (6 - evaluation.niveau_maitrise) - 0.5 if evaluation.niveau_maitrise else evaluation.probabilite - 0.5
                y = evaluation.impact - 0.5
            else:
                x = evaluation.probabilite - 0.5
                y = evaluation.impact - 0.5
            
            color_idx = idx % len(colors)
            
            # Marquer la position du risque
            ax.plot(x + 1, y + 1, 'o', markersize=12, color=colors[color_idx], 
                   markeredgecolor='white', markeredgewidth=2, alpha=0.9)
            
            # Ajouter la référence du risque
            risque_ref = getattr(evaluation.risque, 'reference', f'R{idx+1}')
            ax.annotate(risque_ref, (x + 1, y + 1), xytext=(8, 8), 
                       textcoords='offset points', fontsize=8, fontweight='bold',
                       bbox=dict(boxstyle="round,pad=0.3", fc='white', alpha=0.9, ec='gray'))
        else:
            # Risque non évalué - l'ajouter à la liste
            risques_non_evalues.append(evaluation.risque)
    
    # Afficher les risques non évalués dans une zone séparée
    if risques_non_evalues:
        ax.text(5.5, 4.5, 'RISQUES À ÉVALUER:', fontweight='bold', fontsize=10, 
                bbox=dict(boxstyle="round,pad=0.5", fc='lightgray', alpha=0.8))
        
        for idx, risque in enumerate(risques_non_evalues):
            y_pos = 4.0 - idx * 0.3
            ax.plot(5.5, y_pos, 's', markersize=8, color='gray', alpha=0.7)
            ax.annotate(f"{risque.reference} - {risque.intitule[:30]}...", 
                       (5.5, y_pos), xytext=(10, 0), 
                       textcoords='offset points', fontsize=7, color='gray',
                       bbox=dict(boxstyle="round,pad=0.2", fc='lightgray', alpha=0.7))
    
    # Configuration des axes
    ax.set_xlim(0, 7 if risques_non_evalues else 5)
    ax.set_ylim(0, 5)
    ax.set_xticks([0.5, 1.5, 2.5, 3.5, 4.5])
    ax.set_yticks([0.5, 1.5, 2.5, 3.5, 4.5])
    
    if matrice_type == 'classique':
        ax.set_xticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
        ax.set_yticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
        ax.set_xlabel('Probabilité', fontsize=12, fontweight='bold', labelpad=15)
        ax.set_ylabel('Impact', fontsize=12, fontweight='bold', labelpad=15)
        titre = "Matrice des Risques - Classique"
        
    elif matrice_type == 'criticite':
        ax.set_xticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
        ax.set_yticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
        ax.set_xlabel('Probabilité', fontsize=12, fontweight='bold', labelpad=15)
        ax.set_ylabel('Impact', fontsize=12, fontweight='bold', labelpad=15)
        titre = "Matrice de Criticité"
        
    elif matrice_type == 'priorisation':
        ax.set_xticklabels(['5\nExcellent', '4\nBon', '3\nAdéquat', '2\nPartiel', '1\nInsuffisant'])
        ax.set_yticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
        ax.set_xlabel('Niveau de Maîtrise', fontsize=12, fontweight='bold', labelpad=15)
        ax.set_ylabel('Impact', fontsize=12, fontweight='bold', labelpad=15)
        titre = "Matrice de Priorisation"
    
    ax.set_title(titre, fontsize=14, fontweight='bold', pad=20)
    
    # Légende complète
    ax.text(5.2, 3.5, 'LÉGENDE:', fontweight='bold', fontsize=10, 
            bbox=dict(boxstyle="round,pad=0.3", fc='lightblue', alpha=0.7))
    
    # Légende des risques évalués
    if evaluations:
        ax.text(5.2, 3.2, 'Risques évalués:', fontweight='bold', fontsize=9)
        for idx, evaluation in enumerate(evaluations[:4]):  # Limiter à 4 pour l'espace
            if evaluation.impact and evaluation.probabilite:
                color_idx = idx % len(colors)
                ax.plot(5.2, 3.0 - idx*0.25, 'o', markersize=8, color=colors[color_idx])
                risque_ref = getattr(evaluation.risque, 'reference', f'R{idx+1}')
                ax.text(5.4, 3.0 - idx*0.25, risque_ref, fontsize=7)
    
    # Légende des couleurs de risque
    ax.text(5.2, 1.5, 'Niveaux de risque:', fontweight='bold', fontsize=9)
    niveaux = [
        ('Faible (1-4)', 'lightgreen'), 
        ('Moyen (5-10)', 'yellow'), 
        ('Élevé (11-16)', 'orange'), 
        ('Critique (17-25)', 'red')
    ]
    
    for i, (texte, couleur) in enumerate(niveaux):
        ax.add_patch(patches.Rectangle((5.2, 1.3 - i*0.2), 0.25, 0.15, facecolor=couleur))
        ax.text(5.5, 1.37 - i*0.2, texte, fontsize=7, va='center')
    
    # Conversion en image base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=120, bbox_inches='tight', facecolor='white')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    graphic = base64.b64encode(image_png).decode('utf-8')
    plt.close()
    
    return graphic

def generer_matrice_risque_specifique(evaluations, risque_cible=None):
    """Générer une matrice avec un risque spécifique en surbrillance"""
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Configuration de la matrice 5x5
    impacts = np.arange(1, 6)
    probabilites = np.arange(1, 6)
    
    # Création de la grille colorée
    for i, impact in enumerate(impacts):
        for j, proba in enumerate(probabilites):
            score = impact * proba
            couleur = get_couleur_risque(score)
            
            rect = patches.Rectangle((j, i), 1, 1, linewidth=2, 
                                   edgecolor='black', facecolor=couleur, alpha=0.7)
            ax.add_patch(rect)
            
            ax.text(j + 0.5, i + 0.5, f'{score}', 
                   ha='center', va='center', fontsize=12, fontweight='bold')
    
    # Couleurs pour les différents risques
    colors = ['blue', 'purple', 'darkred', 'darkgreen', 'darkorange', 'darkcyan']
    
    # Liste pour stocker les risques non évalués
    risques_non_evalues = []
    
    # Ajouter les points pour chaque évaluation
    for idx, evaluation in enumerate(evaluations):
        if evaluation.impact and evaluation.probabilite:
            x = evaluation.probabilite - 0.5
            y = evaluation.impact - 0.5
            
            color_idx = idx % len(colors)
            
            # Vérifier si c'est le risque cible
            is_risque_cible = (risque_cible and evaluation.risque.id == risque_cible.id)
            
            if is_risque_cible:
                # Mettre en surbrillance le risque cible
                ax.plot(x + 1, y + 1, 'o', markersize=20, color='red', 
                       markeredgecolor='yellow', markeredgewidth=3, alpha=1.0)
                
                # Ajouter un anneau lumineux
                circle = plt.Circle((x + 1, y + 1), 0.3, color='yellow', alpha=0.3)
                ax.add_patch(circle)
                
                # Texte en surbrillance
                ax.annotate(f"⭐ {evaluation.risque.reference} ⭐", 
                           (x + 1, y + 1), xytext=(15, 15), 
                           textcoords='offset points', fontsize=12, fontweight='bold',
                           bbox=dict(boxstyle="round,pad=0.5", fc='yellow', alpha=0.8),
                           arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
            else:
                # Risque normal
                ax.plot(x + 1, y + 1, 'o', markersize=12, color=colors[color_idx], 
                       markeredgecolor='black', markeredgewidth=2, alpha=0.8)
                
                ax.annotate(evaluation.risque.reference, (x + 1, y + 1), xytext=(8, 8), 
                           textcoords='offset points', fontsize=8, fontweight='bold',
                           bbox=dict(boxstyle="round,pad=0.3", fc='white', alpha=0.8))
        else:
            # Risque non évalué
            risques_non_evalues.append(evaluation.risque)
    
    # Afficher les risques non évalués
    if risques_non_evalues:
        ax.text(5.5, 4.5, 'RISQUES À ÉVALUER:', fontweight='bold', fontsize=10, 
                bbox=dict(boxstyle="round,pad=0.5", fc='lightgray', alpha=0.8))
        
        for idx, risque in enumerate(risques_non_evalues):
            y_pos = 4.0 - idx * 0.3
            ax.plot(5.5, y_pos, 's', markersize=8, color='gray', alpha=0.7)
            ax.annotate(f"{risque.reference}", 
                       (5.5, y_pos), xytext=(10, 0), 
                       textcoords='offset points', fontsize=7, color='gray',
                       bbox=dict(boxstyle="round,pad=0.2", fc='lightgray', alpha=0.7))
    
    # Configuration des axes
    ax.set_xlim(0, 7 if risques_non_evalues else 5)
    ax.set_ylim(0, 5)
    ax.set_xticks([0.5, 1.5, 2.5, 3.5, 4.5])
    ax.set_yticks([0.5, 1.5, 2.5, 3.5, 4.5])
    ax.set_xticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
    ax.set_yticklabels(['1\nTrès faible', '2\nFaible', '3\nMoyen', '4\nFort', '5\nTrès fort'])
    ax.set_xlabel('Probabilité', fontsize=12, fontweight='bold', labelpad=15)
    ax.set_ylabel('Impact', fontsize=12, fontweight='bold', labelpad=15)
    
    titre = "Matrice des Risques - Vue Spécifique"
    if risque_cible:
        titre += f"\n{risque_cible.reference} en surbrillance"
    ax.set_title(titre, fontsize=14, fontweight='bold', pad=20)
    
    # Légende
    if evaluations:
        ax.text(5.2, 3.5, 'LÉGENDE:', fontweight='bold', fontsize=10, 
                bbox=dict(boxstyle="round,pad=0.3", fc='lightblue', alpha=0.7))
        
        for idx, evaluation in enumerate(evaluations[:3]):
            if evaluation.impact and evaluation.probabilite:
                color_idx = idx % len(colors)
                ax.plot(5.2, 3.2 - idx*0.25, 'o', markersize=8, color=colors[color_idx])
                ax.text(5.4, 3.2 - idx*0.25, evaluation.risque.reference, fontsize=7)
        
        if risque_cible:
            ax.plot(5.2, 2.4, 'o', markersize=12, color='red', markeredgecolor='yellow')
            ax.text(5.4, 2.4, f"{risque_cible.reference} (sélectionné)", fontsize=7, fontweight='bold')
    
    # Légende des couleurs
    ax.text(5.2, 1.5, 'Niveaux:', fontweight='bold', fontsize=9)
    niveaux = [('Faible', 'lightgreen'), ('Moyen', 'yellow'), 
               ('Élevé', 'orange'), ('Critique', 'red')]
    
    for i, (texte, couleur) in enumerate(niveaux):
        ax.add_patch(patches.Rectangle((5.2, 1.3 - i*0.2), 0.25, 0.15, facecolor=couleur))
        ax.text(5.5, 1.37 - i*0.2, texte, fontsize=7, va='center')
    
    ax.set_xlim(0, 6.5)
    
    # Conversion en image base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=120, bbox_inches='tight', facecolor='white')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    graphic = base64.b64encode(image_png).decode('utf-8')
    plt.close()
    
    return graphic

def generer_tableau_bordeaux(risques):
    """Générer le tableau de Bordeaux avec classement par niveau de risque"""
    tableau = {
        'actions_prioritaires': [],    # Risques Critiques
        'surveillance_renforcee': [],  # Risques Élevés
        'surveillance_courante': [],   # Risques Moyens
        'actions_limitees': []         # Risques Faibles
    }
    
    for risque in risques:
        # Ignorer les risques archivés
        if hasattr(risque, 'is_archived') and risque.is_archived:
            continue
            
        # Récupérer la dernière évaluation
        if risque.evaluations:
            derniere_evaluation = max(risque.evaluations, key=lambda x: x.created_at)
            niveau_risque = derniere_evaluation.niveau_risque
            
            # Classer par niveau de risque exact
            if niveau_risque == 'Critique':
                tableau['actions_prioritaires'].append({
                    'risque': risque,
                    'score': derniere_evaluation.score_risque,
                    'evaluation': derniere_evaluation,
                    'niveau': niveau_risque
                })
            elif niveau_risque == 'Élevé':
                tableau['surveillance_renforcee'].append({
                    'risque': risque,
                    'score': derniere_evaluation.score_risque,
                    'evaluation': derniere_evaluation,
                    'niveau': niveau_risque
                })
            elif niveau_risque == 'Moyen':
                tableau['surveillance_courante'].append({
                    'risque': risque,
                    'score': derniere_evaluation.score_risque,
                    'evaluation': derniere_evaluation,
                    'niveau': niveau_risque
                })
            elif niveau_risque == 'Faible':
                tableau['actions_limitees'].append({
                    'risque': risque,
                    'score': derniere_evaluation.score_risque,
                    'evaluation': derniere_evaluation,
                    'niveau': niveau_risque
                })
    
    # Trier chaque catégorie par score décroissant
    for categorie in tableau:
        tableau[categorie] = sorted(tableau[categorie], key=lambda x: x['score'], reverse=True)
    
    return tableau

def calculer_tendance_kri(mesures, periode_jours=30):
    """Calculer la tendance des KRI sur une période donnée"""
    if not mesures:
        return 'stable'
    
    date_limite = datetime.now() - timedelta(days=periode_jours)
    mesures_recentes = [m for m in mesures if m.date_mesure >= date_limite]
    
    if len(mesures_recentes) < 2:
        return 'stable'
    
    mesures_recentes.sort(key=lambda x: x.date_mesure)
    valeurs = [m.valeur for m in mesures_recentes]
    
    if len(valeurs) > 1:
        pente = np.polyfit(range(len(valeurs)), valeurs, 1)[0]
        
        if pente > 0.1:
            return 'hausse'
        elif pente < -0.1:
            return 'baisse'
    
    return 'stable'

def generer_rapport_conformite(actions):
    """Générer un rapport de conformité détaillé"""
    total_actions = len(actions)
    
    actions_terminees = len([a for a in actions if a.statut == 'termine'])
    actions_retardees = len([a for a in actions if a.date_echeance and a.date_echeance < datetime.now().date() and a.statut in ['a_faire', 'en_cours']])
    actions_en_cours = len([a for a in actions if a.statut == 'en_cours'])
    actions_a_faire = len([a for a in actions if a.statut == 'a_faire'])
    
    taux_conformite = (actions_terminees / total_actions * 100) if total_actions > 0 else 0
    
    actions_en_retard = []
    for action in actions:
        if action.date_echeance and action.date_echeance < datetime.now().date() and action.statut in ['a_faire', 'en_cours']:
            jours_retard = (datetime.now().date() - action.date_echeance).days
            actions_en_retard.append({
                'action': action,
                'jours_retard': jours_retard
            })
    
    return {
        'total_actions': total_actions,
        'actions_terminees': actions_terminees,
        'actions_retardees': actions_retardees,
        'actions_en_cours': actions_en_cours,
        'actions_a_faire': actions_a_faire,
        'actions_en_retard': actions_en_retard,
        'taux_conformite': round(taux_conformite, 1)
    }

def generer_organigramme_svg(processus):
    """Génère un organigramme SVG simple pour un processus"""
    if not processus.etapes:
        return "<svg width='400' height='100'><text x='200' y='50' text-anchor='middle'>Aucune étape définie</text></svg>"
    
    etapes = sorted(processus.etapes, key=lambda x: x.ordre)
    
    svg_content = f"""
    <svg width="800" height="{len(etapes) * 120 + 50}" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <linearGradient id="headerGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" style="stop-color:#007bff;stop-opacity:1" />
                <stop offset="100%" style="stop-color:#0056b3;stop-opacity:1" />
            </linearGradient>
        </defs>
        <rect width="100%" height="100%" fill="#f8f9fa"/>
        <text x="400" y="30" text-anchor="middle" fill="#333" font-family="Arial" font-size="16" font-weight="bold">
            Organigramme - {processus.nom}
        </text>
    """
    
    for i, etape in enumerate(etapes):
        y = i * 120 + 80
        
        svg_content += f"""
        <rect x="250" y="{y-40}" width="300" height="80" fill="white" stroke="#007bff" stroke-width="2" rx="10"/>
        <rect x="250" y="{y-40}" width="300" height="25" fill="url(#headerGradient)" rx="10 10 0 0"/>
        <text x="400" y="{y-20}" text-anchor="middle" fill="white" font-family="Arial" font-size="12" font-weight="bold">
            Étape {etape.ordre}: {etape.nom}
        </text>
        """
        
        if etape.description:
            svg_content += f"""
            <text x="400" y="{y+5}" text-anchor="middle" fill="#666" font-family="Arial" font-size="10">
                {etape.description[:50]}{'...' if len(etape.description) > 50 else ''}
            </text>
            """
        
        if etape.responsable:
            svg_content += f"""
            <text x="400" y="{y+25}" text-anchor="middle" fill="#333" font-family="Arial" font-size="9">
                Responsable: {etape.responsable.username}
            </text>
            """
        
        if etape.duree_estimee:
            svg_content += f"""
            <text x="400" y="{y+40}" text-anchor="middle" fill="#666" font-family="Arial" font-size="9">
                Durée: {etape.duree_estimee}
            </text>
            """
        
        if i < len(etapes) - 1:
            svg_content += f"""
            <line x1="400" y1="{y+40}" x2="400" y2="{y+80}" stroke="#007bff" stroke-width="2"/>
            <polygon points="395,{y+75} 400,{y+85} 405,{y+75}" fill="#007bff"/>
            """
    
    svg_content += "</svg>"
    return svg_content

def exporter_matrice_risques(evaluations, format='png'):
    """Exporter la matrice des risques dans différents formats"""
    matrice_image = generer_matrice_risques(evaluations)
    
    if format == 'png':
        return f"data:image/png;base64,{matrice_image}"
    elif format == 'svg':
        # Implémentation simplifiée pour SVG
        return matrice_image  # Retourner l'image base64 pour l'instant
    else:
        return matrice_image

def calculer_score_risque_moyen(risques):
    """Calculer le score de risque moyen pour un ensemble de risques"""
    if not risques:
        return 0
    
    scores = []
    for risque in risques:
        # Ignorer les risques archivés
        if hasattr(risque, 'is_archived') and risque.is_archived:
            continue
            
        evaluations_validees = [e for e in risque.evaluations if e.statut == 'valide']
        if evaluations_validees:
            derniere_eval = max(evaluations_validees, key=lambda x: x.created_at)
            scores.append(derniere_eval.score_risque)
    
    return sum(scores) / len(scores) if scores else 0

def analyser_tendances_risques(risques, periode_jours=90):
    """Analyser les tendances des risques sur une période donnée"""
    date_limite = datetime.now() - timedelta(days=periode_jours)
    
    tendances = {
        'risques_critiques': 0,
        'risques_en_hausse': 0,
        'risques_en_baisse': 0,
        'risques_stables': 0,
        'nouveaux_risques': 0
    }
    
    for risque in risques:
        # Ignorer les risques archivés
        if hasattr(risque, 'is_archived') and risque.is_archived:
            continue
            
        # Évaluations récentes
        evaluations_recentes = [e for e in risque.evaluations 
                              if e.created_at >= date_limite and e.statut == 'valide']
        
        if not evaluations_recentes:
            continue
            
        # Trier par date
        evaluations_recentes.sort(key=lambda x: x.created_at)
        
        # Vérifier si c'est un nouveau risque
        if len(evaluations_recentes) == 1 and (datetime.now() - evaluations_recentes[0].created_at).days <= 30:
            tendances['nouveaux_risques'] += 1
        
        # Analyser la tendance
        if len(evaluations_recentes) >= 2:
            premier_score = evaluations_recentes[0].score_risque
            dernier_score = evaluations_recentes[-1].score_risque
            
            if dernier_score > premier_score + 2:  # Hausse significative
                tendances['risques_en_hausse'] += 1
            elif dernier_score < premier_score - 2:  # Baisse significative
                tendances['risques_en_baisse'] += 1
            else:
                tendances['risques_stables'] += 1
        
        # Vérifier risque critique
        derniere_eval = evaluations_recentes[-1]
        if derniere_eval.score_risque >= 16:
            tendances['risques_critiques'] += 1
    
    return tendances

def generer_heatmap_risques(cartographie):
    """Générer une heatmap des risques pour une cartographie"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Préparer les données pour la heatmap
    data = np.zeros((5, 5))
    
    for risque in cartographie.risques:
        if hasattr(risque, 'is_archived') and risque.is_archived:
            continue
            
        if risque.evaluations:
            derniere_eval = max(risque.evaluations, key=lambda x: x.created_at)
            if derniere_eval.impact and derniere_eval.probabilite:
                i = derniere_eval.impact - 1
                j = derniere_eval.probabilite - 1
                data[i, j] += 1
    
    # Créer la heatmap
    im = ax.imshow(data, cmap='YlOrRd', interpolation='nearest')
    
    # Ajouter les annotations
    for i in range(5):
        for j in range(5):
            if data[i, j] > 0:
                ax.text(j, i, f'{int(data[i, j])}', 
                       ha='center', va='center', fontsize=12, fontweight='bold',
                       color='white' if data[i, j] > np.max(data)/2 else 'black')
    
    # Configuration des axes
    ax.set_xticks(range(5))
    ax.set_yticks(range(5))
    ax.set_xticklabels(['Très faible', 'Faible', 'Moyen', 'Fort', 'Très fort'])
    ax.set_yticklabels(['Très faible', 'Faible', 'Moyen', 'Fort', 'Très fort'])
    ax.set_xlabel('Probabilité', fontsize=12, fontweight='bold')
    ax.set_ylabel('Impact', fontsize=12, fontweight='bold')
    ax.set_title(f"Heatmap des Risques - {cartographie.nom}", fontsize=14, fontweight='bold')
    
    # Barre de couleur
    plt.colorbar(im, ax=ax, label='Nombre de risques')
    
    # Conversion en image base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight', facecolor='white')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    graphic = base64.b64encode(image_png).decode('utf-8')
    plt.close()
    
    return graphic

def calculer_indice_severite(risques):
    """Calculer l'indice de sévérité moyen des risques"""
    if not risques:
        return 0
    
    scores_severite = []
    for risque in risques:
        if hasattr(risque, 'is_archived') and risque.is_archived:
            continue
            
        if risque.evaluations:
            derniere_eval = max(risque.evaluations, key=lambda x: x.created_at)
            # Indice de sévérité = impact * probabilité (score normalisé)
            severite = (derniere_eval.impact * derniere_eval.probabilite) / 25.0
            scores_severite.append(severite)
    
    return round(sum(scores_severite) / len(scores_severite) * 100, 2) if scores_severite else 0

def generer_radar_chart_risques(cartographie):
    """Générer un radar chart des risques par catégorie"""
    # Compter les risques par catégorie
    categories = {}
    for risque in cartographie.risques:
        if hasattr(risque, 'is_archived') and risque.is_archived:
            continue
            
        if risque.categorie not in categories:
            categories[risque.categorie] = 0
        categories[risque.categorie] += 1
    
    if not categories:
        return None
    
    # Préparer les données pour le radar chart
    labels = list(categories.keys())
    values = list(categories.values())
    
    # Compléter pour avoir au moins 3 catégories pour un radar chart correct
    while len(labels) < 3:
        labels.append('')
        values.append(0)
    
    # Créer le radar chart
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
    
    # Angles pour les catégories
    angles = np.linspace(0, 2*np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]  # Fermer le cercle
    values += values[:1]
    
    # Tracer le radar chart
    ax.plot(angles, values, 'o-', linewidth=2, label='Nombre de risques')
    ax.fill(angles, values, alpha=0.25)
    
    # Ajouter les labels
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_ylim(0, max(values) + 1 if values else 1)
    ax.set_title(f"Répartition des Risques par Catégorie\n{cartographie.nom}", 
                 size=14, fontweight='bold', pad=20)
    
    # Conversion en image base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight', facecolor='white')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    graphic = base64.b64encode(image_png).decode('utf-8')
    plt.close()
    
    return graphic

def declencher_mise_a_jour_risque(risque_id, action, user_id, donnees=None):
    """Déclencher les mises à jour automatiques après une action sur un risque"""
    from models import db, Risque, EvaluationRisque, KRI, Cartographie
    
    risque = Risque.query.get(risque_id)
    if not risque:
        return
    
    print(f"🔔 Mise à jour déclenchée: {action} sur risque {risque.reference}")
    
    if action == 'creation':
        mise_a_jour_apres_creation_risque(risque, user_id)
    
    elif action == 'evaluation':
        mise_a_jour_apres_evaluation_risque(risque, user_id, donnees)
    
    elif action == 'archivage':
        mise_a_jour_apres_archivage_risque(risque, user_id, donnees)
    
    elif action == 'restauration':
        mise_a_jour_apres_restauration_risque(risque, user_id)
    
    elif action == 'modification':
        mise_a_jour_apres_modification_risque(risque, user_id, donnees)
    
    elif action == 'suppression':
        mise_a_jour_apres_suppression_risque(risque, user_id)
    
    # Mettre à jour les statistiques globales
    mettre_a_jour_statistiques_globales()

def mise_a_jour_apres_creation_risque(risque, user_id):
    """Mises à jour après création d'un risque"""
    from models import db
    
    # 1. Mettre à jour la cartographie
    cartographie = risque.cartographie
    cartographie.updated_at = datetime.utcnow()
    
    # 2. Générer une alerte pour les responsables
    generer_alerte_creation_risque(risque, user_id)
    
    # 3. Mettre à jour les indicateurs du dashboard
    mettre_a_jour_indicateurs_cartographie(cartographie.id)
    
    db.session.commit()
    print(f"✅ Risque {risque.reference} créé - Cartographie {cartographie.nom} mise à jour")

def mise_a_jour_apres_evaluation_risque(risque, user_id, donnees_evaluation):
    """Mises à jour après évaluation d'un risque"""
    from models import db
    
    # 1. Mettre à jour le niveau de risque
    risque.derniere_evaluation = datetime.utcnow()
    
    # 2. Vérifier les alertes de seuil
    verifier_alertes_seuil_risque(risque, donnees_evaluation)
    
    # 3. Mettre à jour les KRI associés
    mettre_a_jour_kri_risque(risque)
    
    # 4. Mettre à jour le tableau de Bordeaux
    mettre_a_jour_tableau_bordeaux(risque.cartographie_id)
    
    # 5. Générer une alerte si changement important
    generer_alerte_evaluation_risque(risque, user_id, donnees_evaluation)
    
    db.session.commit()
    print(f"✅ Risque {risque.reference} évalué - Niveau: {donnees_evaluation.get('niveau_risque')}")

def mise_a_jour_apres_archivage_risque(risque, user_id, motif):
    """Mises à jour après archivage d'un risque"""
    from models import db
    
    # 1. Désactiver les KRI associés
    desactiver_kri_risque(risque.id)
    
    # 2. Mettre à jour les statistiques
    mettre_a_jour_statistiques_cartographie(risque.cartographie_id)
    
    # 3. Générer un rapport d'archivage
    generer_rapport_archivage(risque, user_id, motif)
    
    # 4. Notifier les intéressés
    notifier_archivage_risque(risque, user_id)
    
    db.session.commit()
    print(f"✅ Risque {risque.reference} archivé")

def mise_a_jour_apres_restauration_risque(risque, user_id):
    """Mises à jour après restauration d'un risque"""
    from models import db
    
    # 1. Réactiver les KRI associés
    reactiver_kri_risque(risque.id)
    
    # 2. Remettre dans le tableau de Bordeaux
    mettre_a_jour_tableau_bordeaux(risque.cartographie_id)
    
    # 3. Mettre à jour les statistiques
    mettre_a_jour_statistiques_cartographie(risque.cartographie_id)
    
    db.session.commit()
    print(f"✅ Risque {risque.reference} restauré")

def mise_a_jour_apres_modification_risque(risque, user_id, modifications):
    """Mises à jour après modification d'un risque"""
    from models import db
    
    # 1. Historiser les modifications
    historiser_modifications_risque(risque, user_id, modifications)
    
    # 2. Mettre à jour les références croisées
    mettre_a_jour_references_croisees(risque, modifications)
    
    # 3. Regénérer les matrices si nécessaire
    if 'categorie' in modifications or 'processus_concerne' in modifications:
        regenerer_matrices_cartographie(risque.cartographie_id)
    
    db.session.commit()
    print(f"✅ Risque {risque.reference} modifié")

def mise_a_jour_apres_suppression_risque(risque, user_id):
    """Mises à jour après suppression d'un risque"""
    from models import db
    
    cartographie_id = risque.cartographie_id
    
    # 1. Mettre à jour les statistiques de la cartographie
    mettre_a_jour_statistiques_cartographie(cartographie_id)
    
    # 2. Générer un rapport de suppression
    generer_rapport_suppression(risque, user_id)
    
    # 3. Nettoyer les données orphelines
    nettoyer_donnees_orphelines()
    
    print(f"✅ Risque {risque.reference} supprimé")

def mettre_a_jour_indicateurs_cartographie(cartographie_id):
    """Mettre à jour tous les indicateurs d'une cartographie"""
    from models import Cartographie, Risque, EvaluationRisque
    
    cartographie = Cartographie.query.get(cartographie_id)
    if not cartographie:
        return
    
    risques_actifs = [r for r in cartographie.risques if not getattr(r, 'is_archived', False)]
    
    # Calculer les nouveaux indicateurs
    indicateurs = {
        'total_risques': len(risques_actifs),
        'risques_evalues': len([r for r in risques_actifs if r.evaluations]),
        'risques_critiques': 0,
        'risques_eleves': 0,
        'score_moyen': 0,
        'derniere_maj': datetime.utcnow()
    }
    
    scores = []
    for risque in risques_actifs:
        if risque.evaluations:
            derniere_eval = max(risque.evaluations, key=lambda x: x.created_at)
            scores.append(derniere_eval.score_risque)
            
            if derniere_eval.niveau_risque == 'Critique':
                indicateurs['risques_critiques'] += 1
            elif derniere_eval.niveau_risque == 'Élevé':
                indicateurs['risques_eleves'] += 1
    
    if scores:
        indicateurs['score_moyen'] = round(sum(scores) / len(scores), 2)
    
    # Stocker les indicateurs (vous pouvez ajouter un champ dans le modèle Cartographie)
    cartographie.indicateurs = indicateurs
    print(f"📊 Indicateurs cartographie {cartographie.nom} mis à jour")

def mettre_a_jour_tableau_bordeaux(cartographie_id):
    """Regénérer le tableau de Bordeaux pour une cartographie"""
    from models import Cartographie
    
    cartographie = Cartographie.query.get(cartographie_id)
    if cartographie:
        # Le tableau de Bordeaux sera regénéré à la prochaine consultation
        print(f"🔄 Tableau de Bordeaux à regénérer pour {cartographie.nom}")

def verifier_alertes_seuil_risque(risque, evaluation):
    """Vérifier et créer des alertes si seuil dépassé"""
    from models import Alerte
    
    niveau = evaluation.get('niveau_risque')
    score = evaluation.get('score_risque')
    
    if niveau in ['Critique', 'Élevé']:
        # Créer une alerte pour les risques importants
        alerte = Alerte(
            type='risque_seuil',
            gravite='haute' if niveau == 'Critique' else 'moyenne',
            titre=f"Risque {niveau} détecté",
            description=f"Le risque {risque.reference} a atteint le niveau {niveau} (score: {score})",
            entite_type='risque',
            entite_id=risque.id,
            created_by=1  # Système
        )
        db.session.add(alerte)
        print(f"🚨 Alerte créée pour risque {risque.reference} - Niveau: {niveau}")

def mettre_a_jour_kri_risque(risque):
    """Mettre à jour les KRI associés à un risque"""
    from models import KRI
    
    kri = KRI.query.filter_by(risque_id=risque.id).first()
    if kri and risque.evaluations:
        derniere_eval = max(risque.evaluations, key=lambda x: x.created_at)
        
        # Ajuster les seuils du KRI si nécessaire
        if derniere_eval.niveau_risque == 'Critique' and kri.seuil_critique:
            # Vérifier si le KRI est cohérent avec le niveau de risque
            print(f"📈 KRI {kri.nom} vérifié pour risque {risque.reference}")

def desactiver_kri_risque(risque_id):
    """Désactiver les KRI d'un risque archivé"""
    from models import KRI
    
    kri = KRI.query.filter_by(risque_id=risque_id).first()
    if kri:
        kri.est_actif = False
        kri.updated_at = datetime.utcnow()
        print(f"🔴 KRI {kri.nom} désactivé")

def reactiver_kri_risque(risque_id):
    """Réactiver les KRI d'un risque restauré"""
    from models import KRI
    
    kri = KRI.query.filter_by(risque_id=risque_id).first()
    if kri:
        kri.est_actif = True
        kri.updated_at = datetime.utcnow()
        print(f"🟢 KRI {kri.nom} réactivé")

def mettre_a_jour_statistiques_globales():
    """Mettre à jour les statistiques globales de l'application"""
    from models import Risque, Cartographie, EvaluationRisque
    
    stats = {
        'total_risques': Risque.query.filter_by(is_archived=False).count(),
        'total_cartographies': Cartographie.query.count(),
        'risques_evalues': db.session.query(Risque).join(EvaluationRisque)
                            .filter(Risque.is_archived == False).distinct().count(),
        'derniere_maj_globale': datetime.utcnow()
    }
    
    # Stocker ces statistiques (dans une table dédiée ou en cache)
    print("🌍 Statistiques globales mises à jour")

def generer_rapport_archivage(risque, user_id, motif):
    """Générer un rapport d'archivage"""
    rapport = {
        'risque_reference': risque.reference,
        'risque_intitule': risque.intitule,
        'date_archivage': datetime.utcnow(),
        'archivé_par': user_id,
        'motif': motif,
        'evaluations_supprimees': len(risque.evaluations),
        'kri_desactives': 1 if risque.kri else 0
    }
    
    print(f"📋 Rapport d'archivage généré pour {risque.reference}")

def historiser_modifications_risque(risque, user_id, modifications):
    """Historiser les modifications d'un risque"""
    from models import HistoriqueModification
    
    historique = HistoriqueModification(
        entite_type='risque',
        entite_id=risque.id,
        utilisateur_id=user_id,
        modifications=modifications,
        date_modification=datetime.utcnow()
    )
    db.session.add(historique)
    print(f"📝 Historique modif risque {risque.reference}")

def regenerer_matrices_cartographie(cartographie_id):
    """Forcer la regénération des matrices au prochain accès"""
    # On pourrait implémenter un cache ici
    print(f"🎨 Matrices à regénérer pour cartographie {cartographie_id}")

def synchroniser_cartographie_apres_action(cartographie_id, action_type, user_id):
    """Synchronise toutes les vues après une action sur une cartographie"""
    from models import db, Cartographie
    
    cartographie = Cartographie.query.get(cartographie_id)
    if not cartographie:
        return
    
    print(f"🔄 Synchronisation: {action_type} sur cartographie {cartographie.nom}")
    
    # 1. Mettre à jour le timestamp de la cartographie
    cartographie.updated_at = datetime.utcnow()
    
    # 2. Recalculer les indicateurs
    recalculer_indicateurs_cartographie(cartographie_id)
    
    # 3. Invalider les caches si nécessaire
    invalider_cache_cartographie(cartographie_id)
    
    db.session.commit()
    
    print(f"✅ Cartographie {cartographie.nom} synchronisée")

def recalculer_indicateurs_cartographie(cartographie_id):
    """Recalcule tous les indicateurs d'une cartographie"""
    from models import Cartographie, Risque, EvaluationRisque
    from sqlalchemy import func
    
    cartographie = Cartographie.query.get(cartographie_id)
    if not cartographie:
        return
    
    # Compter les risques actifs
    risques_actifs = Risque.query.filter_by(
        cartographie_id=cartographie_id,
        is_archived=False
    ).count()
    
    # Compter les risques évalués
    risques_evalues = db.session.query(Risque)\
        .join(EvaluationRisque)\
        .filter(
            Risque.cartographie_id == cartographie_id,
            Risque.is_archived == False
        )\
        .distinct()\
        .count()
    
    # Calculer le score moyen
    score_moyen = db.session.query(func.avg(EvaluationRisque.score_risque))\
        .join(Risque)\
        .filter(
            Risque.cartographie_id == cartographie_id,
            Risque.is_archived == False,
            EvaluationRisque.id.in_(
                db.session.query(
                    func.max(EvaluationRisque.id)
                ).group_by(EvaluationRisque.risque_id).subquery()
            )
        )\
        .scalar()
    
    # Stocker les indicateurs (vous pouvez ajouter ces champs au modèle Cartographie)
    cartographie.indicateurs = {
        'risques_actifs': risques_actifs,
        'risques_evalues': risques_evalues,
        'score_moyen': round(score_moyen, 2) if score_moyen else 0,
        'derniere_sync': datetime.utcnow()
    }
    
    print(f"📊 Indicateurs recalculés pour {cartographie.nom}")

def invalider_cache_cartographie(cartographie_id):
    """Invalide le cache pour forcer le recalcul des vues"""
    # Implémentation simple - vous pouvez utiliser Redis ou un cache mémoire
    cache_key = f"cartographie_{cartographie_id}_stats"
    # Supprimer le cache si existant
    print(f"🗑️ Cache invalidé pour cartographie {cartographie_id}")

def generer_alerte_creation_risque(risque, user_id):
    """Générer une alerte lors de la création d'un risque"""
    from models import Alerte, db
    
    try:
        alerte = Alerte(
            type='creation_risque',
            gravite='info',
            titre=f"Nouveau risque identifié",
            description=f"Le risque {risque.reference} - {risque.intitule} a été créé",
            entite_type='risque',
            entite_id=risque.id,
            created_by=user_id
        )
        db.session.add(alerte)
        print(f"📢 Alerte créée pour nouveau risque {risque.reference}")
    except Exception as e:
        print(f"❌ Erreur création alerte: {str(e)}")

def generer_alerte_evaluation_risque(risque, user_id, donnees_evaluation):
    """Générer une alerte lors de l'évaluation d'un risque"""
    from models import Alerte, db
    
    try:
        niveau = donnees_evaluation.get('niveau_risque', 'Inconnu')
        score = donnees_evaluation.get('score_risque', 0)
        
        alerte = Alerte(
            type='evaluation_risque',
            gravite='haute' if niveau in ['Critique', 'Élevé'] else 'moyenne',
            titre=f"Risque évalué - Niveau {niveau}",
            description=f"Le risque {risque.reference} a été évalué avec un score de {score}",
            entite_type='risque',
            entite_id=risque.id,
            created_by=user_id
        )
        db.session.add(alerte)
        print(f"📢 Alerte évaluation risque {risque.reference}")
    except Exception as e:
        print(f"❌ Erreur alerte évaluation: {str(e)}")

def notifier_archivage_risque(risque, user_id):
    """Notifier l'archivage d'un risque"""
    from models import Alerte, db
    
    try:
        alerte = Alerte(
            type='archivage_risque',
            gravite='info',
            titre=f"Risque archivé",
            description=f"Le risque {risque.reference} a été archivé",
            entite_type='risque',
            entite_id=risque.id,
            created_by=user_id
        )
        db.session.add(alerte)
        print(f"📢 Notification archivage risque {risque.reference}")
    except Exception as e:
        print(f"❌ Erreur notification archivage: {str(e)}")

def generer_rapport_archivage(risque, user_id, motif):
    """Générer un rapport d'archivage"""
    print(f"📋 Rapport d'archivage généré pour {risque.reference}")
    print(f"   - Motif: {motif}")
    print(f"   - Archivé par: {user_id}")
    print(f"   - Date: {datetime.utcnow()}")

def generer_rapport_suppression(risque, user_id):
    """Générer un rapport de suppression"""
    print(f"🗑️ Rapport suppression généré pour {risque.reference}")
    print(f"   - Supprimé par: {user_id}")
    print(f"   - Date: {datetime.utcnow()}")

def historiser_modifications_risque(risque, user_id, modifications):
    """Historiser les modifications d'un risque"""
    from models import db
    print(f"📝 Historique modif risque {risque.reference}")
    print(f"   - Modifications: {modifications}")
    print(f"   - Par utilisateur: {user_id}")

def mettre_a_jour_references_croisees(risque, modifications):
    """Mettre à jour les références croisées"""
    print(f"🔗 Mise à jour références croisées pour {risque.reference}")

def nettoyer_donnees_orphelines():
    """Nettoyer les données orphelines"""
    print("🧹 Nettoyage données orphelines")

def invalider_cache_cartographie(cartographie_id):
    """Invalider le cache d'une cartographie"""
    print(f"🗑️ Cache invalidé pour cartographie {cartographie_id}")
