import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from neo4j import GraphDatabase

def check_hatim_overlap():
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
    
    print("--- CHECKING HATIM CONNECTIVITY ---")
    with driver.session() as session:
        # Find products bought by Hatim AND someone else
        result = session.run("""
            MATCH (u1:UserNode {username: 'hatim'})-[:ACHETE]->(p:ProductNode)<-[:ACHETE]-(u2:UserNode)
            WHERE u1 <> u2
            RETURN p.name, collect(u2.username) as buddies
        """)
        overlap = list(result)
        
        if overlap:
            print(f" 'hatim' is connected via:")
            for record in overlap:
                print(f"   - {record['p.name']} (also bought by: {record['buddies']})")
        else:
            print(" 'hatim' is an ISLAND (Isolated Node).")
            print("   Reason: He only bought items that NOBODY else has bought yet.")
            print("   Purchases:")
            
            # List his purchases to be clear
            mine = session.run("MATCH (u:UserNode {username: 'hatim'})-[:ACHETE]->(p:ProductNode) RETURN p.name")
            for r in mine:
                print(f"     * {r['p.name']}")

    driver.close()

if __name__ == '__main__':
    check_hatim_overlap()
