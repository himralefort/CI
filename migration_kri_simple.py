#!/usr/bin/env python3
"""
Migration simple pour ajouter les champs d'archivage KRI
Exécutez: python migration_kri_simple.py
"""

import sys
import os

# Ajouter le chemin de votre application
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from sqlalchemy import text

def execute_migration():
    print("🚀 DÉBUT DE LA MIGRATION KRI")
    print("=" * 50)
    
    with app.app_context():
        try:
            # Test de connexion
            print("📡 Connexion à la base de données...")
            db.session.execute(text("SELECT 1"))
            print("✅ Connexion réussie")
            
            # Liste des commandes de migration
            migrations = [
                # KRI - Champs d'archivage
                ("ALTER TABLE kri ADD COLUMN est_actif BOOLEAN DEFAULT TRUE", "est_actif"),
                ("ALTER TABLE kri ADD COLUMN archived_at TIMESTAMP", "archived_at"),
                ("ALTER TABLE kri ADD COLUMN archived_by INTEGER", "archived_by"), 
                ("ALTER TABLE kri ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "updated_at"),
                ("ALTER TABLE kri ADD COLUMN created_by INTEGER", "created_by"),
                
                # Mesure KRI
                ("ALTER TABLE mesure_kri ADD COLUMN created_by INTEGER", "mesure_kri created_by"),
            ]
            
            # Exécuter chaque migration
            for sql, nom_colonne in migrations:
                try:
                    print(f"🔄 Ajout de {nom_colonne}...")
                    db.session.execute(text(sql))
                    print(f"  ✅ {nom_colonne} - SUCCÈS")
                except Exception as e:
                    print(f"  ⚠️ {nom_colonne} - EXISTE DÉJÀ: {str(e)}")
            
            # Mise à jour des données existantes
            print("\n🔄 Mise à jour des données existantes...")
            
            try:
                db.session.execute(text("UPDATE kri SET updated_at = created_at WHERE updated_at IS NULL"))
                print("  ✅ Dates de mise à jour synchronisées")
            except Exception as e:
                print(f"  ⚠️ Synchronisation dates: {e}")
                
            try:
                # Trouver un admin ou utiliser l'utilisateur 1
                result = db.session.execute(text("SELECT id FROM user WHERE role = 'admin' OR username = 'admin' LIMIT 1"))
                admin_id = result.scalar()
                
                if admin_id:
                    db.session.execute(text(f"UPDATE kri SET created_by = {admin_id} WHERE created_by IS NULL"))
                    db.session.execute(text(f"UPDATE mesure_kri SET created_by = {admin_id} WHERE created_by IS NULL"))
                    print(f"  ✅ Données créées par l'admin (ID: {admin_id})")
                else:
                    db.session.execute(text("UPDATE kri SET created_by = 1 WHERE created_by IS NULL"))
                    db.session.execute(text("UPDATE mesure_kri SET created_by = 1 WHERE created_by IS NULL"))
                    print("  ✅ Données créées par l'utilisateur 1")
            except Exception as e:
                print(f"  ⚠️ Attribution créateur: {e}")
            
            # Commit des changements
            db.session.commit()
            
            print("\n🎉 MIGRATION TERMINÉE AVEC SUCCÈS!")
            print("=" * 50)
            print("Champs ajoutés:")
            print("  • kri.est_actif (boolean)")
            print("  • kri.archived_at (timestamp)") 
            print("  • kri.archived_by (integer)")
            print("  • kri.updated_at (timestamp)")
            print("  • kri.created_by (integer)")
            print("  • mesure_kri.created_by (integer)")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ ERREUR CRITIQUE: {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

def verifier_migration():
    """Vérifier que la migration a bien fonctionné"""
    print("\n🔍 VÉRIFICATION DE LA MIGRATION")
    print("=" * 30)
    
    with app.app_context():
        try:
            # Vérifier les nouvelles colonnes
            colonnes = [
                ('kri', 'est_actif'),
                ('kri', 'archived_at'),
                ('kri', 'archived_by'),
                ('kri', 'updated_at'), 
                ('kri', 'created_by'),
                ('mesure_kri', 'created_by')
            ]
            
            for table, colonne in colonnes:
                try:
                    result = db.session.execute(text(f"SELECT {colonne} FROM {table} LIMIT 1"))
                    print(f"  ✅ {table}.{colonne} - PRÊT")
                except Exception as e:
                    print(f"  ❌ {table}.{colonne} - MANQUANT: {e}")
            
            # Compter les KRI
            result = db.session.execute(text("SELECT COUNT(*) FROM kri"))
            nb_kri = result.scalar()
            print(f"  📊 {nb_kri} KRI dans la base")
            
            result = db.session.execute(text("SELECT COUNT(*) FROM kri WHERE est_actif = true"))
            nb_actifs = result.scalar()
            print(f"  📊 {nb_actifs} KRI actifs")
            
        except Exception as e:
            print(f"❌ Erreur vérification: {e}")

if __name__ == "__main__":
    print("MIGRATION KRI - Archivage et gestion")
    print("Cette migration ajoute les champs nécessaires pour:")
    print("  • Archiver/restaurer les KRI")
    print("  • Suivre qui a créé/modifié")
    print("  • Gestion complète du cycle de vie")
    print()
    
    # Demander confirmation
    reponse = input("Voulez-vous continuer? (oui/non): ").strip().lower()
    
    if reponse in ['oui', 'o', 'yes', 'y']:
        execute_migration()
        verifier_migration()
        
        print("\n🎯 PROCHAINES ÉTAPES:")
        print("1. Redémarrez votre application Flask")
        print("2. Testez les nouvelles fonctionnalités:")
        print("   - /kri/<id>/archiver")
        print("   - /kri/<id>/restaurer") 
        print("   - /kri/<id>/modifier")
        print("   - /kris/archives")
    else:
        print("❌ Migration annulée")