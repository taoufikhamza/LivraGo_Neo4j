import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from neo4j import GraphDatabase

def verify_lait():
    uri = "bolt://localhost:7687"
    auth = ("neo4j", "P@ssw0rd")
    
    # Partial names from user screenshot
    p1_part = "Lait pasteurisé"
    p2_part = "Liquide vaisselle"
    
    print(f"--- VERIFICATION: {p1_part} <-> {p2_part} ---")
    
    query = """
    MATCH (p1:ProductNode)-[r:BOUGHT_WITH]-(p2:ProductNode)
    WHERE p1.name CONTAINS $n1 AND p2.name CONTAINS $n2
    RETURN p1.name, type(r), p2.name
    """
    
    driver = GraphDatabase.driver(uri, auth=auth)
    with driver.session() as session:
        results = session.run(query, n1=p1_part, n2=p2_part)
        data = list(results)
        
        if not data:
            print("❌ AUCUN LIEN TROUVÉ (Pas de relation BOUGHT_WITH).")
            # Check if nodes exist separately
            check_nodes = session.run("MATCH (n:ProductNode) WHERE n.name CONTAINS $n1 OR n.name CONTAINS $n2 RETURN n.name", n1=p1_part, n2=p2_part)
            print("Existence des produits :")
            for record in check_nodes:
                print(f"   - {record['n.name']}")
        else:
            print(f"✅ LIEN TROUVÉ ! (Preuve que le système marche)")
            for record in data:
                print(f"   {record['p1.name']} <---> {record['p2.name']}")
            
    driver.close()

if __name__ == '__main__':
    verify_lait()
