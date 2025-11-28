# fix_missing_columns.py
import sqlite3
import os
from app import app, db

def fix_missing_columns():
    """Ajoute les colonnes manquantes à la table evaluations_risque"""
    
    db_path = 'instance/controle_interne.db'
    
    with app.app_context():
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Vérifier les colonnes existantes
            cursor.execute("PRAGMA table_info(evaluations_risque)")
            columns = [column[1] for column in cursor.fetchall()]
            print("Colonnes existantes:", columns)
            
            # Colonnes à ajouter
            missing_columns = [
                ('niveau_maitrise_val', 'INTEGER'),
                ('niveau_maitrise_conf', 'INTEGER')
            ]
            
            for column_name, column_type in missing_columns:
                if column_name not in columns:
                    print(f"➕ Ajout de la colonne {column_name}...")
                    cursor.execute(f'''
                        ALTER TABLE evaluations_risque 
                        ADD COLUMN {column_name} {column_type}
                    ''')
                    print(f"✅ Colonne {column_name} ajoutée avec succès")
                else:
                    print(f"✅ La colonne {column_name} existe déjà")
            
            conn.commit()
            conn.close()
            print("✅ Toutes les colonnes manquantes ont été ajoutées")
            return True
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False

if __name__ == '__main__':
    fix_missing_columns()
