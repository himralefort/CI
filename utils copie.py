import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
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

def generer_matrice_risques(evaluations):
    """Générer une matrice des risques visuelle"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Configuration de la matrice
    probabilites = np.arange(1, 6)
    impacts = np.arange(1, 6)
    
    # Création de la grille
    for i in impacts:
        for p in probabilites:
            score = i * p
            if score <= 4:
                couleur = 'lightgreen'
            elif score <= 10:
                couleur = 'yellow'
            elif score <= 16:
                couleur = 'orange'
            else:
                couleur = 'red'
            
            ax.add_patch(plt.Rectangle((p-0.5, i-0.5), 1, 1, 
                                     facecolor=couleur, alpha=0.7))
    
    # Ajout des points pour chaque risque
    for eval in evaluations:
        ax.plot(eval.probabilite, eval.impact, 'bo', markersize=10)
        ax.text(eval.probabilite, eval.impact, str(eval.risque.reference), 
                fontsize=8, ha='center', va='center', color='white', weight='bold')
    
    ax.set_xlabel('Probabilité')
    ax.set_ylabel('Impact')
    ax.set_title('Matrice des Risques')
    ax.set_xticks(probabilites)
    ax.set_yticks(impacts)
    ax.set_xlim(0.5, 5.5)
    ax.set_ylim(0.5, 5.5)
    ax.grid(True, alpha=0.3)
    
    # Conversion en image base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    graphic = base64.b64encode(image_png).decode('utf-8')
    plt.close()
    
    return graphic

def generer_tableau_bordeaux(risques):
    """Générer le tableau de Bordeaux"""
    tableau = {
        'actions_prioritaires': [],
        'surveillance_renforcee': [],
        'surveillance_courante': [],
        'actions_limitees': []
    }
    
    for risque in risques:
        # Récupérer la dernière évaluation validée
        evaluation_validee = next((e for e in risque.evaluations 
                                if e.statut == 'valide'), None)
        
        if evaluation_validee:
            score = evaluation_validee.impact * evaluation_validee.probabilite
            
            if score >= 16:
                tableau['actions_prioritaires'].append(risque)
            elif score >= 10:
                tableau['surveillance_renforcee'].append(risque)
            elif score >= 5:
                tableau['surveillance_courante'].append(risque)
            else:
                tableau['actions_limitees'].append(risque)
    
    return tableau

def calculer_tendance_kri(mesures, periode_jours=30):
    """Calculer la tendance des KRI sur une période donnée"""
    date_limite = datetime.now() - timedelta(days=periode_jours)
    mesures_recentes = [m for m in mesures if m.date_mesure >= date_limite]
    
    if len(mesures_recentes) < 2:
        return 'stable'
    
    valeurs = [m.valeur for m in mesures_recentes]
    if valeurs[-1] > valeurs[0] * 1.1:
        return 'hausse'
    elif valeurs[-1] < valeurs[0] * 0.9:
        return 'baisse'
    else:
        return 'stable'

def generer_rapport_conformite(actions):
    """Générer un rapport de conformité"""
    total_actions = len(actions)
    actions_terminees = len([a for a in actions if a.statut == 'termine'])
    actions_retardees = len([a for a in actions if a.statut == 'retarde'])
    actions_en_cours = len([a for a in actions if a.statut == 'en_cours'])
    
    taux_conformite = (actions_terminees / total_actions * 100) if total_actions > 0 else 0
    
    return {
        'total_actions': total_actions,
        'actions_terminees': actions_terminees,
        'actions_retardees': actions_retardees,
        'actions_en_cours': actions_en_cours,
        'taux_conformite': taux_conformite
    }


def generer_organigramme_svg(processus):
    """Génère un organigramme SVG simple pour un processus"""
    # Implémentation basique - peut être étendue avec graphviz ou autre lib
    etapes = processus.etapes.order_by(EtapeProcessus.ordre).all()
    
    svg_content = f"""
    <svg width="800" height="{len(etapes) * 120}" xmlns="http://www.w3.org/2000/svg">
        <rect width="100%" height="100%" fill="white"/>
    """
    
    for i, etape in enumerate(etapes):
        y = i * 120 + 60
        svg_content += f"""
        <rect x="300" y="{y-30}" width="200" height="60" fill="#f8f9fa" stroke="#007bff" stroke-width="2" rx="5"/>
        <text x="400" y="{y}" text-anchor="middle" fill="#333" font-family="Arial" font-size="14">
            {etape.nom}
        </text>
        <text x="400" y="{y+15}" text-anchor="middle" fill="#666" font-family="Arial" font-size="10">
            Étape {etape.ordre}
        </text>
        """
        if i < len(etapes) - 1:
            svg_content += f"""
            <line x1="400" y1="{y+30}" x2="400" y2="{y+90}" stroke="#007bff" stroke-width="2"/>
            <polygon points="395,{y+85} 400,{y+95} 405,{y+85}" fill="#007bff"/>
            """
    
    svg_content += "</svg>"
    return svg_content
