# migration_fix_lien_processus.py
import sqlite3
import os
from app import app, db

def migration_fix_lien_processus():
    with app.app_context():
        try:
            db_path = 'instance/controle_interne.db'
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            print("🔄 Vérification de la table lien_processus...")
            
            # Vérifier les colonnes de lien_processus
            cursor.execute("PRAGMA table_info(lien_processus)")
            columns = [column[1] for column in cursor.fetchall()]
            print(f"Colonnes actuelles: {columns}")
            
            # Ajouter la colonne label si elle n'existe pas
            if 'label' not in columns:
                print("🔄 Ajout de la colonne 'label' à lien_processus...")
                cursor.execute("ALTER TABLE lien_processus ADD COLUMN label VARCHAR(100)")
                print("✅ Colonne 'label' ajoutée avec succès")
            else:
                print("✅ Colonne 'label' existe déjà")
            
            # Vérifier les autres colonnes nécessaires
            required_columns = ['type_lien', 'processus_id', 'etape_source_id', 'etape_cible_id']
            for col in required_columns:
                if col not in columns:
                    print(f"🔄 Ajout de la colonne '{col}' à lien_processus...")
                    cursor.execute(f"ALTER TABLE lien_processus ADD COLUMN {col} VARCHAR(20)")
            
            conn.commit()
            conn.close()
            
            print("✅ Migration lien_processus terminée avec succès !")
            
        except Exception as e:
            print(f"❌ Erreur lors de la migration: {e}")
            if 'conn' in locals():
                conn.rollback()
                conn.close()

if __name__ == '__main__':
    migration_fix_lien_processus()