import os
import django
from neomodel import db

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.graph_models import ProductNode, UserNode

def seed_users_and_purchases():
    print("--- Seeding Users and Purchases into Neo4j ---")
    
    # 1. Créer quelques utilisateurs fictifs
    users_data = ['Alice', 'Bob', 'Charlie', 'David']
    users = {}
    for name in users_data:
        u = UserNode.nodes.first_or_none(username=name)
        if not u:
            u = UserNode(username=name, role='client').save()
        users[name] = u
        print(f"User: {name}")

    
    products_scenario_a = ['Lait entier naturel stérilisé UHT 6x1L - JAOUDA', 'Pain au chocolat pur beurre x4 unités', 'Fromage 96 portions la vache qui rit'] # Café pas trouvé avant, on met fromage
    products_scenario_b = ['Thon Sandwich à la sauce tomate 115g - JOLY', 'Pain rond beldi x5 unités', 'Poms boisson gazeuse goût pomme 25cl'] # Chips/Coca pas sûrs, on adapte

    # Helper function to find node
    def get_prod(name):
        return ProductNode.nodes.first_or_none(name=name)

    # Alice et Bob achètent le Scénario A
    for name in ['Alice', 'Bob']:
        u = users[name]
        print(f"--- Achats de {name} (Petit Déj) ---")
        for prod_name in products_scenario_a:
            p = get_prod(prod_name)
            if p:
                if not u.purchased.is_connected(p):
                    u.purchased.connect(p, {'quantite': 2})
                    print(f"  Acheté: {prod_name}")
            else:
                print(f"   Produit introuvable: {prod_name}")

    # Charlie achète le Scénario B
    u = users['Charlie']
    print(f"--- Achats de Charlie (Repas) ---")
    for prod_name in products_scenario_b:
        p = get_prod(prod_name)
        if p:
            if not u.purchased.is_connected(p):
                u.purchased.connect(p, {'quantite': 1})
                print(f"  Acheté: {prod_name}")

    # David achète un mix (Lait + Thon) -> Crée un lien faible entre les deux clusters
    u = users['David']
    p1 = get_prod(products_scenario_a[0]) # Lait
    p2 = get_prod(products_scenario_b[0]) # Thon
    if p1: u.purchased.connect(p1)
    if p2: u.purchased.connect(p2)
    print(f"--- Achats de David (Mix) ---")

    print("\n Seeding terminé. Testez les recommandations sur le site !")

if __name__ == '__main__':
    seed_users_and_purchases()
