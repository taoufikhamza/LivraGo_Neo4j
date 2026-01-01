import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from neo4j import GraphDatabase

def check_overlap():
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
    
    print("--- CHECKING CONNECTIVITY ---")
    with driver.session() as session:
        # Find common products between mama and test
        result = session.run("""
            MATCH (u1:UserNode {username: 'mama'})-[:ACHETE]->(p:ProductNode)<-[:ACHETE]-(u2:UserNode {username: 'test'})
            RETURN p.name
        """)
        common = [r['p.name'] for r in result]
        
        if common:
            print(f"✅ Users ARE connected via: {common}")
        else:
            print("❌ Users are NOT connected (Different products).")
            print("   mama bought: Lessive, Haagen-Dazs...")
            print("   test bought: Banane, Orange...")
            print("   -> No bridge between them yet.")

    driver.close()

if __name__ == '__main__':
    check_overlap()
