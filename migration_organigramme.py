# migration_organigramme.py
import sqlite3
import os
from app import app, db

def migrate_organigramme():
    with app.app_context():
        try:
            # Vérifier si la base de données existe
            db_path = 'instance/controle_interne.db'
            if not os.path.exists(db_path):
                print("📁 Création de la base de données...")
                db.create_all()
                print("✅ Base de données créée avec succès !")
                return

            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            print("🔄 Début de la migration de l'organigramme...")
            
            # Vérifier les colonnes pour etape_processus
            cursor.execute("PRAGMA table_info(etape_processus)")
            columns = [column[1] for column in cursor.fetchall()]
            
            # Ajouter type_etape si nécessaire
            if 'type_etape' not in columns:
                print("🔄 Ajout de la colonne type_etape à etape_processus...")
                cursor.execute("ALTER TABLE etape_processus ADD COLUMN type_etape VARCHAR(20) DEFAULT 'action'")
            
            # Ajouter position_x si nécessaire
            if 'position_x' not in columns:
                print("🔄 Ajout de la colonne position_x à etape_processus...")
                cursor.execute("ALTER TABLE etape_processus ADD COLUMN position_x INTEGER DEFAULT 0")
            
            # Ajouter position_y si nécessaire
            if 'position_y' not in columns:
                print("🔄 Ajout de la colonne position_y à etape_processus...")
                cursor.execute("ALTER TABLE etape_processus ADD COLUMN position_y INTEGER DEFAULT 0")
            
            # Vérifier et créer les nouvelles tables
            tables_a_creer = ['lien_processus', 'zone_risque_organigramme', 'point_decision']
            
            for table in tables_a_creer:
                cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
                if not cursor.fetchone():
                    print(f"🔄 Création de la table {table}...")
            
            # Créer toutes les tables manquantes
            db.create_all()
            
            conn.commit()
            conn.close()
            
            print("✅ Migration terminée avec succès !")
            print("📊 Tables disponibles :")
            print("   - etape_processus (avec type_etape, position_x, position_y)")
            print("   - lien_processus (liens entre étapes)")
            print("   - zone_risque_organigramme (zones de risque)")
            print("   - point_decision (points de décision)")
            
        except Exception as e:
            print(f"❌ Erreur lors de la migration: {e}")
            if 'conn' in locals():
                conn.rollback()
                conn.close()

if __name__ == '__main__':
    migrate_organigramme()
