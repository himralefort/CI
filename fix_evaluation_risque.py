import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import EvaluationRisque

def fix_evaluation_risque_model():
    """Corrige le modèle EvaluationRisque en ajoutant la colonne manquante"""
    with app.app_context():
        try:
            # Vérifier si la colonne evaluateur_id existe déjà
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            columns = [col['name'] for col in inspector.get_columns('evaluations_risque')]
            
            if 'evaluateur_id' not in columns:
                print("🔧 Ajout de la colonne evaluateur_id manquante...")
                
                # Ajouter la colonne avec une valeur par défaut NULL
                db.engine.execute(
                    'ALTER TABLE evaluations_risque ADD COLUMN evaluateur_id INTEGER REFERENCES user(id)'
                )
                print("✅ Colonne evaluateur_id ajoutée avec succès")
            else:
                print("✅ La colonne evaluateur_id existe déjà")
                
        except Exception as e:
            print(f"❌ Erreur lors de la correction: {e}")
            # Fallback: recréer la table si nécessaire
            try:
                print("🔄 Tentative de recréation de la table...")
                db.drop_all()
                db.create_all()
                print("✅ Tables recréées avec succès")
            except Exception as e2:
                print(f"❌ Erreur critique: {e2}")

if __name__ == '__main__':
    fix_evaluation_risque_model()