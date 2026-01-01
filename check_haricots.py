import os
import django
from neomodel import db

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import Produit

def check_haricots():
    search_term = "Haricots"
    print(f"Searching MySQL for '{search_term}'...")
    p_sql = Produit.objects.filter(nom__icontains=search_term).first()
    
    if not p_sql:
        print(" 'Haricots' not found in MySQL.")
        return

    print(f"Found: '{p_sql.nom}' (ID: {p_sql.id}, Cat: {p_sql.categorie})")
    
    # Check Neo4j Connectivity (Standalone style)
    from neo4j import GraphDatabase
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
    
    query_purchases = """
    MATCH (p:ProductNode {name: $name})<-[r:ACHETE]-(u:UserNode)
    RETURN count(u) as purchases
    """
    
    query_recos = """
    MATCH (p:ProductNode {name: $name})<-[:ACHETE]-(u:UserNode)-[:ACHETE]->(rec:ProductNode)
    WHERE p <> rec
    RETURN rec.name, count(u) as freq
    ORDER BY freq DESC
    LIMIT 3
    """

    with driver.session() as session:
        # Check purchases
        res = session.run(query_purchases, name=p_sql.nom).single()
        count = res['purchases'] if res else 0
        print(f"Neo4j: Purchased {count} times.")
        
        # Check potential recos
        print("Potential Collaborative Recos:")
        res_recos = session.run(query_recos, name=p_sql.nom)
        found = False
        for r in res_recos:
            print(f" - {r['rec.name']} (Shared Users: {r['freq']})")
            found = True
        
        if not found:
            print(" -> None (Will fallback to Category)")

    driver.close()

if __name__ == '__main__':
    check_haricots()
