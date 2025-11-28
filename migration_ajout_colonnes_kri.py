#!/usr/bin/env python3
"""
Migration corrigée pour SQLite - Version robuste
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# Créer une app minimale pour la migration
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///controle_interne.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

def migration_corrigee():
    """Migration corrigée pour SQLite"""
    
    with app.app_context():
        try:
            print("🔧 Début de la migration corrigée...")
            
            # D'abord, vérifier la structure actuelle
            with db.engine.connect() as conn:
                result = conn.execute(db.text("PRAGMA table_info(kri)"))
                colonnes_existantes = [col[1] for col in result.fetchall()]
                
                print("Colonnes existantes:", colonnes_existantes)
                
                # Définir les colonnes à ajouter
                colonnes_a_ajouter = [
                    ('est_actif', 'BOOLEAN DEFAULT 1'),
                    ('archived_at', 'DATETIME'),
                    ('archived_by', 'INTEGER'),
                    ('updated_at', 'DATETIME'),
                    ('created_by', 'INTEGER')
                ]
                
                # Ajouter les colonnes manquantes
                for nom_colonne, type_colonne in colonnes_a_ajouter:
                    if nom_colonne not in colonnes_existantes:
                        try:
                            conn.execute(db.text(f'ALTER TABLE kri ADD COLUMN {nom_colonne} {type_colonne}'))
                            print(f"✅ Colonne '{nom_colonne}' ajoutée")
                        except Exception as e:
                            print(f"❌ Erreur lors de l'ajout de {nom_colonne}: {e}")
                    else:
                        print(f"⚠️ Colonne '{nom_colonne}' existe déjà")
                
                # Mettre à jour les valeurs par défaut pour est_actif
                try:
                    conn.execute(db.text('UPDATE kri SET est_actif = 1 WHERE est_actif IS NULL'))
                    print("✅ Valeurs par défaut pour est_actif mises à jour")
                except Exception as e:
                    print(f"⚠️ Erreur lors de la mise à jour des valeurs: {e}")
                
                # Mettre à jour updated_at avec la valeur de created_at pour les enregistrements existants
                try:
                    conn.execute(db.text('UPDATE kri SET updated_at = created_at WHERE updated_at IS NULL'))
                    print("✅ Valeurs updated_at initialisées")
                except Exception as e:
                    print(f"⚠️ Erreur lors de l'initialisation de updated_at: {e}")
                
                db.session.commit()
            
            print("🎉 Migration corrigée terminée avec succès!")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Erreur lors de la migration: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    migration_corrigee()
