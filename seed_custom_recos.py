import os
import django
import sys

# Configuration de l'environnement Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.graph_models import ProductNode

from neomodel import db

def create_manual_connection(keyword1, keyword2):
    try:
        # Recherche du premier produit
        query1 = f"MATCH (p:ProductNode) WHERE toLower(p.name) CONTAINS toLower('{keyword1}') RETURN p LIMIT 1"
        results1, _ = db.cypher_query(query1)
        if not results1:
            print(f"❌ Aucun produit trouvé pour '{keyword1}'")
            return
        
        node1 = ProductNode.inflate(results1[0][0])
        
        # Recherche du deuxieme produit
        query2 = f"MATCH (p:ProductNode) WHERE toLower(p.name) CONTAINS toLower('{keyword2}') RETURN p LIMIT 1"
        results2, _ = db.cypher_query(query2)
        if not results2:
            print(f"❌ Aucun produit trouvé pour '{keyword2}'")
            return
            
        node2 = ProductNode.inflate(results2[0][0])
        
        if node1.uid == node2.uid:
            print(f"⚠️  Même produit trouvé pour '{keyword1}' et '{keyword2}'. Pas de connexion.")
            return

        # Connexion
        if not node1.bought_with.is_connected(node2):
            node1.bought_with.connect(node2)
            print(f"✅  Connecté : {node1.name}  <--->  {node2.name}")
        else:
            print(f"ℹ️  Déjà connecté : {node1.name}  <--->  {node2.name}")

    except Exception as e:
        print(f"Erreur : {e}")

if __name__ == "__main__":
    print("--- Création de relations manuelles ---")
    
    # 1. Thon <-> Pain (ou equivalent)
    # Cherchons "Pain" (souvent 'Pain de mie' ou 'Toast') et "Thon"
    create_manual_connection("Thon", "Pain")
    
    # 2. Lait <-> Céréales (ou Chocolat)
    create_manual_connection("Lait", "Chocolat")
    
    # 3. Pates <-> Sauce
    create_manual_connection("Pates", "Sauce")
    
    # 4. Chips <-> Coca (ou Soda)
    create_manual_connection("Chips", "Coca")
    
    # 5. Café <-> Sucre (ou Lait)
    create_manual_connection("Café", "Sucre")

    print("\n--- Terminé. Vous pouvez tester sur le site ! ---")
