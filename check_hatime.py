import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from neo4j import GraphDatabase

def check_hatime():
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
    
    print("--- LISTING ALL USERS IN NEO4J ---")
    with driver.session() as session:
        res = session.run("MATCH (u:UserNode) RETURN u.username ORDER BY u.username")
        users = [r['u.username'] for r in res]
        print(f"Found {len(users)} users:")
        for u in users:
            print(f" - '{u}'")
            
        if 'hatime' in users:
             print("Wait, hatime IS in the list?!")


    driver.close()

if __name__ == '__main__':
    check_hatime()
