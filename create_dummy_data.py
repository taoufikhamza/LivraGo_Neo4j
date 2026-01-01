import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from neomodel import db, clear_neo4j_database
# Connection is handled by livrago/apps.py using manual driver injection
# from django.conf import settings
# db.set_connection(settings.NEO4J_BOLT_URL)

from livrago.graph_models import ProductNode, CategoryNode, UserNode

def create_initial_data():
    print("Nettoyage de la base Neo4j...")
    clear_neo4j_database(db)

    print("Creation des categories...")
    # Creation des categories
    cat_fruits = CategoryNode(name="Fruits et Légumes").save()
    cat_boucherie = CategoryNode(name="Boucherie et Volaille").save()
    cat_laitier = CategoryNode(name="Produits laitiers et œufs").save()

    print("Creation des produits...")
    # Produits - Fruits et Legumes
    p1 = ProductNode(name="Pastèque tigrée", price=49.00, stock=20, image_url="pasteque.jpg").save()
    p1.category.connect(cat_fruits)

    p2 = ProductNode(name="Ananas à la pièce", price=23.90, stock=15, image_url="ananas.jpg").save()
    p2.category.connect(cat_fruits)

    p3 = ProductNode(name="Kiwi 500g", price=27.95, stock=30, image_url="kiwi.jpg").save()
    p3.category.connect(cat_fruits)
    
    # Produits - Boucherie
    p4 = ProductNode(name="Poulet entier 1.2kg", price=45.50, stock=10).save()
    p4.category.connect(cat_boucherie)

    # Produits - Laitier
    p5 = ProductNode(name="Lait UHT 1L", price=9.50, stock=100).save()
    p5.category.connect(cat_laitier)

    p6 = ProductNode(name="Beurre Doux 200g", price=25.00, stock=50).save()
    p6.category.connect(cat_laitier)

    p7 = ProductNode(name="Yaourt Nature x4", price=12.00, stock=80).save()
    p7.category.connect(cat_laitier)

    print("Creation des relations 'Achete Ensemble' (Simulation)...")
    # Pasteque souvent achetee avec Ananas
    p1.bought_with.connect(p2)
    p2.bought_with.connect(p1)

    # Courgette avec Tomate
    p4.bought_with.connect(p3)
    p3.bought_with.connect(p4)

    print("Creation des livreurs...")
    # Livreurs avec positions fictives (Casablanca)
    # Centre Casa: ~33.5731, -7.5898
    UserNode(username="Livreur 1", role="livreur", latitude=33.5731, longitude=-7.5898, is_available=1).save()
    UserNode(username="Livreur 2", role="livreur", latitude=33.5800, longitude=-7.6000, is_available=1).save()
    UserNode(username="Livreur 3 (Occupé)", role="livreur", latitude=33.5900, longitude=-7.6100, is_available=0).save()

    print("Termine ! Donnees LivraGo inserees.")

if __name__ == "__main__":
    create_initial_data()
