# fix_database.py
import sqlite3
import os
from app import app

def fix_evaluateur_id_column():
    """Ajoute la colonne evaluateur_id manquante à la table evaluations_risque"""
    
    # Chemin vers votre base de données
    db_path = 'instance/controle_interne.db'  # Ajustez selon votre configuration
    
    with app.app_context():
        try:
            # Connexion directe à la base SQLite
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Vérifier si la colonne existe déjà
            cursor.execute("PRAGMA table_info(evaluations_risque)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'evaluateur_id' not in columns:
                print("➕ Ajout de la colonne evaluateur_id...")
                
                # Ajouter la colonne
                cursor.execute('''
                    ALTER TABLE evaluations_risque 
                    ADD COLUMN evaluateur_id INTEGER REFERENCES user(id)
                ''')
                
                conn.commit()
                print("✅ Colonne evaluateur_id ajoutée avec succès")
            else:
                print("✅ La colonne evaluateur_id existe déjà")
                
            conn.close()
            return True
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False

if __name__ == '__main__':
    fix_evaluateur_id_column()