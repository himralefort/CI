import sqlite3
import os
from app import app, db

def repair_database():
    """Script de réparation complète de la base de données"""
    with app.app_context():
        try:
            db_path = 'instance/controle_interne.db'
            
            # Vérifier si la base de données existe
            if not os.path.exists(db_path):
                print("📦 Création d'une nouvelle base de données...")
                db.create_all()
                _create_default_admin()
                print("✅ Base de données créée avec succès !")
                return
            
            print("🔧 Début de la réparation de la base de données...")
            
            # 1. Réparer les tables existantes
            _repair_existing_tables(db_path)
            
            # 2. Créer les tables manquantes
            print("🔄 Création des tables manquantes...")
            db.create_all()
            
            # 3. Vérifier et créer l'admin par défaut
            _create_default_admin()
            
            print("✅ Réparation terminée avec succès !")
            
        except Exception as e:
            print(f"❌ Erreur lors de la réparation: {e}")
            import traceback
            traceback.print_exc()

def _repair_existing_tables(db_path):
    """Réparer les tables existantes"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Liste des tables à réparer avec leurs colonnes requises
        tables_to_repair = {
            'lien_processus': {
                'label': 'VARCHAR(100) DEFAULT ""',
                'type_lien': 'VARCHAR(50) DEFAULT "sequence"',
                'processus_id': 'INTEGER',
                'etape_source_id': 'INTEGER',
                'etape_cible_id': 'INTEGER',
                'position_x': 'FLOAT DEFAULT 0',
                'position_y': 'FLOAT DEFAULT 0',
                'direction': 'VARCHAR(50) DEFAULT "bas"'
            },
            'etape_processus': {
                'type_etape': 'VARCHAR(20) DEFAULT "action"',
                'position_x': 'INTEGER DEFAULT 0',
                'position_y': 'INTEGER DEFAULT 0',
                'couleur': 'VARCHAR(20) DEFAULT "#007bff"',
                'largeur': 'INTEGER DEFAULT 120',
                'hauteur': 'INTEGER DEFAULT 60',
                'updated_at': 'DATETIME'
            },
            'processus': {
                'largeur_canvas': 'INTEGER DEFAULT 2000',
                'hauteur_canvas': 'INTEGER DEFAULT 1500',
                'zoom_par_defaut': 'FLOAT DEFAULT 1.0',
                'a_besoin_sync': 'BOOLEAN DEFAULT TRUE',
                'derniere_sync_organigramme': 'DATETIME',
                'nb_etapes': 'INTEGER DEFAULT 0',
                'nb_liens': 'INTEGER DEFAULT 0',
                'updated_at': 'DATETIME'
            },
            'recommandation': {
                'risque_id': 'INTEGER',
                'responsable_id': 'INTEGER',
                'created_by': 'INTEGER',
                'updated_at': 'DATETIME',
                'taux_avancement': 'INTEGER DEFAULT 0'  # ← Ajouté
            },
            'plan_action': {
                'risque_id': 'INTEGER',
                'recommandation_id': 'INTEGER',
                'responsable_id': 'INTEGER',
                'created_by': 'INTEGER',
                'updated_at': 'DATETIME',
                'pourcentage_realisation': 'INTEGER DEFAULT 0'  # ← Ajouté
            },
            'constatation': {
                'risque_id': 'INTEGER',
                'created_by': 'INTEGER'
            },
            'audit': {
                'equipe_audit_ids': 'VARCHAR(500)',
                'created_by': 'INTEGER',
                'updated_at': 'DATETIME'
            }
        }
        
        # Réparer chaque table
        for table_name, columns in tables_to_repair.items():
            _repair_table(cursor, table_name, columns)
        
        conn.commit()
        print("✅ Toutes les tables réparées avec succès")
        
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def _repair_table(cursor, table_name, required_columns):
    """Réparer une table spécifique"""
    try:
        # Vérifier si la table existe
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
        if not cursor.fetchone():
            print(f"   ⏭️  Table {table_name} n'existe pas, sera créée automatiquement")
            return
        
        # Obtenir les colonnes existantes
        cursor.execute(f"PRAGMA table_info({table_name})")
        existing_columns = {column[1]: column for column in cursor.fetchall()}
        
        print(f"   🔍 Vérification de la table {table_name}...")
        
        # Ajouter les colonnes manquantes
        for col_name, col_type in required_columns.items():
            if col_name not in existing_columns:
                print(f"      ➕ Ajout de {col_name} ({col_type})...")
                cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}")
        
    except Exception as e:
        print(f"      ❌ Erreur avec {table_name}: {e}")

def _create_default_admin():
    """Créer l'utilisateur admin par défaut"""
    from models import User
    from datetime import datetime
    
    try:
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@entreprise.com',
                role='admin',
                department='Direction Générale',
                created_at=datetime.utcnow()
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("✅ Utilisateur admin créé (username: admin, password: admin123)")
        else:
            print("✅ Utilisateur admin existe déjà")
    except Exception as e:
        print(f"⚠️  Impossible de créer l'admin: {e}")

def check_database_health():
    """Vérifier l'état de la base de données"""
    with app.app_context():
        try:
            from models import User, Audit, Risque, Processus
            
            print("🔍 Diagnostic de la base de données...")
            
            # Vérifier les tables principales
            tables_to_check = [
                ('User', User),
                ('Audit', Audit),
                ('Risque', Risque),
                ('Processus', Processus),
                ('Recommandation', None),
                ('PlanAction', None),
                ('Constatation', None)
            ]
            
            for table_name, model in tables_to_check:
                try:
                    if model:
                        count = model.query.count()
                        print(f"   ✅ {table_name}: {count} enregistrements")
                    else:
                        # Pour les tables sans modèle direct
                        conn = sqlite3.connect('instance/controle_interne.db')
                        cursor = conn.cursor()
                        table_name_lower = table_name.lower()
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name_lower}")
                        count = cursor.fetchone()[0]
                        conn.close()
                        print(f"   ✅ {table_name}: {count} enregistrements")
                except Exception as e:
                    print(f"   ❌ {table_name}: Erreur - {e}")
            
            print("📊 Diagnostic terminé")
            
        except Exception as e:
            print(f"❌ Erreur lors du diagnostic: {e}")

if __name__ == '__main__':
    print("=" * 50)
    print("🛠️  OUTIL DE RÉPARATION DE BASE DE DONNÉES")
    print("=" * 50)
    
    # Réparer la base de données
    repair_database()
    
    print("\n" + "=" * 50)
    
    # Vérifier l'état après réparation
    check_database_health()
    
    print("=" * 50)
    print("🎉 Opérations terminées!")
