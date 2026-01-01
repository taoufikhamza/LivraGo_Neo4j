
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from neomodel import db, clear_neo4j_database
from neo4j import GraphDatabase

# Inject driver manually
try:
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
    db.driver = driver
except Exception:
    pass

from livrago.models import Produit
from livrago.graph_models import ProductNode, CategoryNode

def sync_all():
    print("Nettoyage de Neo4j...")
    clear_neo4j_database(db)

    print("Synchronisation des produits MySQL -> Neo4j...")
    count = 0
    
    # Dictionnaire pour garder une ref vers les noeuds crees (pour les relations apres)
    # Cle = partie du nom ou nom complet pour identification facile
    nodes_map = {}

    all_products = Produit.objects.all()
    for p in all_products:
        # CATEGORIE
        cat_name = p.categorie if p.categorie else "Autre"
        cat_node = CategoryNode.nodes.first_or_none(name=cat_name)
        if not cat_node:
            cat_node = CategoryNode(name=cat_name).save()
        
        # PRODUIT
        # On utilise le nom EXACT de MySQL
        prod_node = ProductNode(
            name=p.nom,
            price=float(p.prix),
            stock=10, # Default stock as it might not be in MySQL
            image_url=p.image.url if p.image else "",
            description=p.description or ""
        ).save()
        
        prod_node.category.connect(cat_node)
        nodes_map[p.nom] = prod_node
        count += 1
        
    print(f"{count} produits synchronisés.")

    print(" Création des relations 'Acheté Ensemble' (Simulation sur données réelles)...")
    
    # Helper to connect nodes by partial name match
    def connect_by_name(name1_part, name2_part):
        n1 = None
        n2 = None
        
        # Find matches
        for name, node in nodes_map.items():
            if name1_part.lower() in name.lower():
                n1 = node
            if name2_part.lower() in name.lower():
                n2 = node
        
        if n1 and n2 and n1.uid != n2.uid:
            n1.bought_with.connect(n2)
            n2.bought_with.connect(n1)
            print(f"Connected: '{n1.name}' <-> '{n2.name}'")
        else:
            print(f"Could not connect '{name1_part}' and '{name2_part}' (Not found)")

    # Simulation de relations logiques basées sur les données vues dans MySQL
    connect_by_name("Ananas", "Kiwi")           # Fruits
    connect_by_name("Pastèque", "Ananas")       # Pastèque -> Ananas
    connect_by_name("Lait entier", "Yaourt")    # Laitier
    connect_by_name("Baguette", "Fromage frais") # Petit dej
    connect_by_name("Poulet entier", "Epaule")   # Viande
    connect_by_name("Sidi Ali", "Al boustane")   # Boissons
    
    print("Terminé.")

if __name__ == "__main__":
    sync_all()
