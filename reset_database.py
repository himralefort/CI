# reset_database_complet.py
from app import app, db
from models import User

def reset_database_complet():
    with app.app_context():
        try:
            print("Début de la réinitialisation complète de la base de données...")
            
            # Supprimer toutes les tables
            print("Suppression de toutes les tables...")
            db.drop_all()
            
            # Recréer toutes les tables
            print("Création de toutes les tables...")
            db.create_all()
            
            # Créer un utilisateur admin
            admin = User(
                username='admin',
                email='admin@example.com',
                role='admin',
                department='Administration'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            
            print("Base de données réinitialisée avec succès!")
            print("Utilisateur admin créé:")
            print(f"  Username: admin")
            print(f"  Email: admin@example.com") 
            print(f"  Password: admin123")
            print(f"  Role: admin")
            
        except Exception as e:
            db.session.rollback()
            print(f"Erreur lors de la réinitialisation: {e}")
            import traceback
            traceback.print_exc()
            raise

if __name__ == "__main__":
    reset_database_complet()
