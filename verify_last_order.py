import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from livrago.models import LigneCommande, Commande
from livrago.graph_models import UserNode, ProductNode

def verify_latest():
    print("--- VERIFICATION DERNIERE COMMANDE ---")
    User = get_user_model()
    try:
        user = User.objects.get(username='hamza')
    except User.DoesNotExist:
        print("❌ User 'hamza' not found")
        return

    # Get last command
    last_cmd = Commande.objects.filter(client=user).last()
    if not last_cmd:
        print("❌ Pas de commande trouvée pour hamza")
        return

    print(f"Dernière commande: {last_cmd.numero_commande} (ID: {last_cmd.id})")
    lines = LigneCommande.objects.filter(commande=last_cmd)
    
    neo_user = UserNode.nodes.first_or_none(username='hamza')
    if not neo_user:
         print("❌ User Node 'hamza' missing in Neo4j!")
         return

    print(f"Items dans la commande ({lines.count()}):")
    success_count = 0
    for l in lines:
        p_name = l.produit.nom
        p_node = ProductNode.nodes.first_or_none(name=p_name)
        
        status = "❓"
        if p_node:
            if neo_user.purchased.is_connected(p_node):
                status = "✅ REL: OK"
                success_count += 1
            else:
                status = "❌ REL: MISSING"
        else:
            status = "❌ NODE: MISSING"
            
        print(f"   - {p_name[:30]}... : {status}")

    if success_count == lines.count():
        print(f"\n🎉 SUCCÈS TOTAL: {success_count}/{lines.count()} produits synchronisés!")
    else:
        print(f"\n⚠️ ATTENTION: Seuls {success_count}/{lines.count()} produits sont synchronisés.")

if __name__ == '__main__':
    verify_latest()
