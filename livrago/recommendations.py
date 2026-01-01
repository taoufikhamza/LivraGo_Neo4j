from neomodel import db
from neo4j import GraphDatabase
from .graph_models import ProductNode



def get_similar_products(product_name, limit=3):
    """
    Recommande des produits de la meme categorie.
    """
    try:
        product = ProductNode.nodes.get(name=product_name)
        
        # Priorite 1: Produits "BOUGHT_WITH" (Souvent achetes ensemble)
        # Priorite 2: Produits de la meme categorie
        
        query = """
        MATCH (p:ProductNode {name: $name})
        OPTIONAL MATCH (p)-[:BOUGHT_WITH]-(bought:ProductNode)
        WITH p, collect(distinct bought) as bought_products
        
        MATCH (p)-[:BELONGS_TO]->(c:CategoryNode)<-[:BELONGS_TO]-(cat_product:ProductNode)
        WHERE NOT cat_product IN bought_products AND cat_product.uid <> p.uid
        WITH bought_products, collect(distinct cat_product) as cat_products
        
        WITH bought_products + cat_products as all_recos
        UNWIND all_recos as reco
        RETURN reco
        LIMIT $limit
        """
        
        results, meta = list(product.cypher(query, {"name": product_name, "limit": limit}))
        
        # Results est une liste de listes (rows), chaque row contient les colonnes du RETURN
        # Ici on retourne 'reco'
        recommendations = [ProductNode.inflate(row[0]) for row in results]
        
        return recommendations
    except Exception as e:
        print(f"Erreur Neo4j: {e}")
        return []

def get_collaborative_filtering_recos(product_name, limit=5):
    """
    Recommande des produits basés sur "Les clients qui ont acheté ça ont aussi acheté..."
    Utilise un driver autonome pour éviter les conflits de config Django/Neomodel.
    """
    driver = None
    try:
        # Credientials hardcoded or from safe env - ensures this works regardless of global settings breakdown
        driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
        
        query = """
        MATCH (p:ProductNode {name: $name})<-[:ACHETE]-(u:UserNode)-[:ACHETE]->(rec:ProductNode)
        WHERE p <> rec
        RETURN rec.name as name, rec.price as price, rec.image_url as image, rec.category as category, count(u) as frequency
        ORDER BY frequency DESC
        LIMIT $limit
        """
        
        recommendations = []
        with driver.session() as session:
            result = session.run(query, name=product_name, limit=limit)
            raw_recos = []
            for record in result:
                raw_recos.append({
                    'nom': record['name'],
                    'prix': record['price'],
                    'image': record['image'] or "",
                    'score': record['frequency'],
                    'category': record['category']
                })
        
        # Resolve MySQL IDs
        if raw_recos:
            from .models import Produit
            names = [r['nom'] for r in raw_recos]
            products = Produit.objects.filter(nom__in=names).values('id', 'nom')
            id_map = {p['nom']: p['id'] for p in products}
            
            for r in raw_recos:
                if r['nom'] in id_map:
                    r['id'] = id_map[r['nom']]
                    recommendations.append(r)

        return recommendations
    except Exception as e:
        print(f"Erreur Recommandation Collaborative (Standalone): {e}")
        try:
            with open('reco_debug.log', 'a') as f:
                f.write(f"Error in collab recos for '{product_name}': {e}\n")
        except:
            pass
        return []
    finally:
        if driver:
            driver.close()
