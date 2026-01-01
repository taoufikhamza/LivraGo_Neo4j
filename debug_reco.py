import os
import django
from neomodel import db

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.graph_models import ProductNode, UserNode
from livrago.recommendations import get_collaborative_filtering_recos

def debug():
    product_name = "Lait entier naturel stérilisé UHT 6x1L - JAOUDA"
    print(f"--- Debugging Recos for: {product_name} ---")
    
    # 1. Check if Node exists
    node = ProductNode.nodes.first_or_none(name=product_name)
    if not node:
        print("❌ ProductNode NOT found!")
    else:
        print(f"✅ ProductNode UID: {node.uid}")

    # 2. Check ACHETE relationships
    query_rels = """
    MATCH (p:ProductNode {name: $name})<-[r:ACHETE]-(u:UserNode)
    RETURN u.username, r.quantite
    """
    results, _ = db.cypher_query(query_rels, {'name': product_name})
    print(f"Purchased by: {results}")

    # 3. specific check for Pain au chocolat
    pain_name = "Pain au chocolat pur beurre x4 unités"
    pain_node = ProductNode.nodes.first_or_none(name=pain_name)
    if pain_node:
        print(f"Checking 'Pain au chocolat' node: Found")
        # Check if users bought it
        results_pain, _ = db.cypher_query(query_rels, {'name': pain_name})
        print(f"'Pain au chocolat' bought by: {results_pain}")
    else:
        print(f"Checking 'Pain au chocolat' node: NOT Found (Exact name mismatch?)")

    # 4. Run function
    recos = get_collaborative_filtering_recos(product_name)
    print("--- Recos Results ---")
    for r in recos:
        print(r)

if __name__ == '__main__':
    debug()
