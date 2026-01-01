import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from livrago.models import LigneCommande, Commande
from livrago.graph_models import UserNode, ProductNode

def diagnose():
    print("--- DIAGNOSTIC SYNCHRONISATION ---")
    User = get_user_model()
    
    # 1. Ask for recent user
    last_user = User.objects.last()
    print(f"1. Dernier utilisateur MySQL: '{last_user.username}' (Role: {last_user.role})")
    
    # 2. Check Neo4j Node
    neo_user = UserNode.nodes.first_or_none(username=last_user.username)
    if neo_user:
        print(f"2. ✅ Neo4j User Node existe: Oui (UID: {neo_user.uid})")
    else:
        print(f"2. ❌ Neo4j User Node existe: NON")
        
    # 3. Check Purchases in MySQL
    cmds = Commande.objects.filter(client=last_user)
    print(f"3. Commandes MySQL trouvées: {cmds.count()}")
    
    total_lines = 0
    for c in cmds:
        lines = LigneCommande.objects.filter(commande=c)
        print(f"   - Commande {c.numero_commande}: {lines.count()} lignes")
        total_lines += lines.count()
        for l in lines:
            print(f"     > Produit: {l.produit.nom} (Qte: {l.quantite})")
            
            # 4. Check Individual Relationship in Neo4j
            if neo_user:
                 p_node = ProductNode.nodes.first_or_none(name=l.produit.nom)
                 if p_node:
                     is_connected = neo_user.purchased.is_connected(p_node)
                     print(f"       -> Relation Neo4j 'ACHETE': {'✅ OUI' if is_connected else '❌ NON'}")
                 else:
                     print(f"       -> ❌ Node Produit Neo4j introuvable pour '{l.produit.nom}'")

    if total_lines > 0 and neo_user:
        rels = neo_user.purchased.all()
        print(f"4. Total Relations 'ACHETE' dans Neo4j: {len(rels)}")
    
    # 5. Manual Signal Test
    print("\n--- TEST MANUEL DU SIGNAL ---")
    if total_lines > 0:
        l = LigneCommande.objects.filter(commande__client=last_user).last()
        print(f"Tentative de resynchronisation manuelle pour: {l.produit.nom}...")
        try:
            from livrago.signals import sync_purchase_and_relationships
            sync_purchase_and_relationships(sender=LigneCommande, instance=l, created=True)
            print("Signal exécuté sans erreur Python.")
        except Exception as e:
            print(f"❌ ERREUR SIGNAL: {e}")

if __name__ == '__main__':
    diagnose()
