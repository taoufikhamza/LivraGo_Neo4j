import os
import django
from neomodel import db

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import Produit
from livrago.graph_models import ProductNode

def check_names():
    # 1. Get from MySQL (ID 183 based on logs)
    try:
        p_sql = Produit.objects.get(id=183)
        print(f"MySQL ID 183: '{p_sql.nom}'")
        print(f"MySQL Bytes : {p_sql.nom.encode('utf-8')}")
    except Produit.DoesNotExist:
        print("MySQL ID 183 not found. Searching by name 'Lait'...")
        p_sql = Produit.objects.filter(nom__icontains="Lait entier").first()
        if p_sql:
            print(f"Found MySQL: '{p_sql.nom}' (ID: {p_sql.id})")
        else:
            print("Product not found in MySQL")
            return

    # 2. Get from Neo4j
    p_neo = ProductNode.nodes.first_or_none(name=p_sql.nom)
    if p_neo:
        print(f"Neo4j Found : '{p_neo.name}'")
        print(f"Neo4j Bytes : {p_neo.name.encode('utf-8')}")
        print("✅ Match confirmed")
    else:
        print("❌ Neo4j Node NOT found via exact match.")
        # Fuzzy search
        results, _ = db.cypher_query("MATCH (n:ProductNode) WHERE n.name CONTAINS 'Lait' RETURN n.name")
        print("Neo4j 'Lait' candidates:")
        for r in results:
            print(f" - '{r[0]}' : {r[0].encode('utf-8')}")

if __name__ == '__main__':
    check_names()
