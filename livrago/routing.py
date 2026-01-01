from .graph_models import UserNode
from neomodel import db

def find_nearest_livreur(pickup_lat, pickup_lon):
    """
    Trouve le livreur disponible le plus proche des coordonnees de retrait.
    Utilise la distance Euclidienne (approximation suffisante pour ce test).
    """
    try:
        # On recupere tous les livreurs disponibles
        # Calcul de distance directement en Cypher
        # distance = sqrt((lat1-lat2)^2 + (lon1-lon2)^2)
        
        query = """
        MATCH (u:UserNode)
        WHERE u.role = 'livreur' AND u.is_available = 1
        WITH u, sqrt((u.latitude - $lat)^2 + (u.longitude - $lon)^2) AS dist
        RETURN u, dist
        ORDER BY dist ASC
        LIMIT 1
        """
        
        results, meta = db.cypher_query(query, {"lat": pickup_lat, "lon": pickup_lon})
        
        if results:
             # results[0] est [noeud, distance]
             node = UserNode.inflate(results[0][0])
             distance = results[0][1]
             return node, distance
        
        return None, None

    except Exception as e:
        print(f"Erreur de routing: {e}")
        return None, None
