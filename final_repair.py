# final_repair.py
import sqlite3
import os
from app import app, db

def final_repair():
    """Réparation finale des problèmes restants"""
    with app.app_context():
        try:
            db_path = 'instance/controle_interne.db'
            
            print("🔧 Réparation finale de la base de données...")
            
            # 1. Réparer la table risque
            _repair_risque_table(db_path)
            
            # 2. Réparer la table plan_action (nom correct)
            _repair_plan_action_table(db_path)
            
            # 3. Recréer toutes les tables avec les bons noms
            print("🔄 Recréation de toutes les tables...")
            db.drop_all()
            db.create_all()
            
            # 4. Créer l'admin
            _create_default_admin()
            
            print("✅ Réparation finale terminée avec succès !")
            
        except Exception as e:
            print(f"❌ Erreur lors de la réparation finale: {e}")
            import traceback
            traceback.print_exc()

def _repair_risque_table(db_path):
    """Réparer spécifiquement la table risque"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("   🔧 Réparation de la table risque...")
        
        # Colonnes manquantes pour risque
        risque_columns = {
            'is_archived': 'BOOLEAN DEFAULT FALSE',
            'archived_at': 'DATETIME',
            'archived_by': 'INTEGER',
            'archive_reason': 'TEXT'
        }
        
        # Vérifier les colonnes existantes
        cursor.execute("PRAGMA table_info(risque)")
        existing_columns = [column[1] for column in cursor.fetchall()]
        
        for col_name, col_type in risque_columns.items():
            if col_name not in existing_columns:
                print(f"      ➕ Ajout de {col_name} à risque...")
                cursor.execute(f"ALTER TABLE risque ADD COLUMN {col_name} {col_type}")
        
        conn.commit()
        print("   ✅ Table risque réparée")
        
    except Exception as e:
        conn.rollback()
        print(f"   ❌ Erreur réparation risque: {e}")
    finally:
        conn.close()

def _repair_plan_action_table(db_path):
    """Vérifier et réparer la table plan_action"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("   🔧 Vérification de la table plan_action...")
        
        # Vérifier si la table existe avec le bon nom
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name='plan_action' OR name='planaction')")
        tables = cursor.fetchall()
        
        if not tables:
            print("   ℹ️  La table plan_action sera créée automatiquement")
        else:
            for table in tables:
                print(f"   ℹ️  Table trouvée: {table[0]}")
        
    except Exception as e:
        print(f"   ❌ Erreur vérification plan_action: {e}")
    finally:
        conn.close()

def _create_default_admin():
    """Créer l'utilisateur admin par défaut"""
    from models import User
    from datetime import datetime
    
    try:
        # Vérifier si la table User existe et fonctionne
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
            print("✅ Utilisateur admin créé")
        else:
            print("✅ Utilisateur admin existe déjà")
    except Exception as e:
        print(f"⚠️  Impossible de créer l'admin: {e}")

def verify_fix():
    """Vérifier que tous les problèmes sont résolus"""
    with app.app_context():
        try:
            from models import User, Audit, Risque, Processus, Recommandation, PlanAction, Constatation
            
            print("\n🔍 Vérification finale...")
            
            # Test de chaque modèle
            models_to_test = [
                ('User', User),
                ('Audit', Audit),
                ('Risque', Risque),
                ('Processus', Processus),
                ('Recommandation', Recommandation),
                ('PlanAction', PlanAction),
                ('Constatation', Constatation)
            ]
            
            all_ok = True
            
            for name, model in models_to_test:
                try:
                    count = model.query.count()
                    print(f"   ✅ {name}: {count} enregistrements - OK")
                except Exception as e:
                    print(f"   ❌ {name}: ERREUR - {e}")
                    all_ok = False
            
            if all_ok:
                print("\n🎉 TOUS LES PROBLÈMES SONT RÉSOLUS !")
                print("✨ Votre application devrait maintenant fonctionner correctement")
            else:
                print("\n⚠️  Il reste des problèmes à résoudre")
                
        except Exception as e:
            print(f"❌ Erreur lors de la vérification: {e}")

if __name__ == '__main__':
    print("=" * 50)
    print("🛠️  RÉPARATION FINALE")
    print("=" * 50)
    
    final_repair()
    verify_fix()
    
    print("=" * 50)