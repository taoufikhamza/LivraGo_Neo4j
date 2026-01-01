import os
import django
import random
from datetime import timedelta
from django.utils import timezone

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import User, Produit, Commande, LigneCommande
from livrago.graph_models import UserNode, ProductNode

def seed_mysql_orders():
    print("--- Seeding MySQL Orders (Syncs to Neo4j automatically via Signals) ---")
    
    # 1. Get or Create Users
    users_data = ['Alice', 'Bob', 'Charlie', 'David']
    users = []
    for name in users_data:
        # Create user with a dummy email and password
        u, created = User.objects.get_or_create(username=name, defaults={'email': f"{name.lower()}@example.com", 'role': 'client'})
        if created:
            u.set_password('password123')
            u.save()
            print(f"Created User: {name}")
        else:
            print(f"Found User: {name}")
        users.append(u)

    # 2. Get Products (Using existing ones)
    all_products = list(Produit.objects.all())
    if not all_products:
        print("❌ Aurez des produits dans la base MySQL avant de lancer ce script.")
        return
    
    print(f"Found {len(all_products)} products.")
    
    # 3. Define Purchase Scenarios (To create patterns)
    # Scenario 1: Breakfast Lovers (Milk, Bread, Coffee/Juice)
    scenario_1 = [p for p in all_products if "lait" in p.nom.lower() or "pain" in p.nom.lower() or "jus" in p.nom.lower()]
    
    # Scenario 2: Snackers (Chips, Soda, Biscuits)
    scenario_2 = [p for p in all_products if "chips" in p.nom.lower() or "boisson" in p.nom.lower() or "biscuit" in p.nom.lower()]

    # Fallback if specific products not found
    if not scenario_1: scenario_1 = all_products[:3]
    if not scenario_2: scenario_2 = all_products[3:6]

    # 4. Create Orders
    def create_order(client, products):
        if not products: return
        
        # Create Commande
        cmd = Commande.objects.create(
            client=client,
            montant_total=sum(p.prix for p in products), # Simple sum
            statut='Validée',
            paiement_statut='Payé'
        )
        
        # Create Lines (This triggers the signals!)
        for p in products:
            LigneCommande.objects.create(
                commande=cmd,
                produit=p,
                quantite=random.randint(1, 3)
            )
        print(f"✅ Commande créée pour {client.username} avec {len(products)} produits.")

    # Alice & Bob -> Scenario 1 (Strong correlation)
    create_order(users[0], scenario_1) # Alice
    create_order(users[1], scenario_1) # Bob

    # Charlie -> Scenario 2
    create_order(users[2], scenario_2) # Charlie

    # David -> Mixed
    mixed_products = [scenario_1[0], scenario_2[0]] if scenario_1 and scenario_2 else all_products[:2]
    create_order(users[3], mixed_products) # David

    print("\n--- Terminé ---")
    print("La table MySQL 'livrago_lignecommande' est maintenant remplie.")
    print("Neo4j a été mis à jour automatiquement via les signaux.")

if __name__ == '__main__':
    seed_mysql_orders()
