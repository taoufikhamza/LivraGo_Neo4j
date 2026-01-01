import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from neo4j import GraphDatabase
from livrago.models import LigneCommande, Commande
from livrago.signals import sync_purchase_and_relationships

def force_sync_hatime():
    print("--- FORCING SYNC FOR HATIME ---")
    
    # 1. Find the MySQL Order(s)
    # Search for lines containing "Pastèque" or "Tagine"
    lines = LigneCommande.objects.filter(produit__nom__icontains="soyer_large_match")
    # Actually, let's filter by user if possible, or broad search
    
    # Try finding user 'hatime' (or similar) first
    from django.contrib.auth import get_user_model
    User = get_user_model()
    users = User.objects.filter(username__icontains="hatim")
    
    if not users.exists():
        print("❌ MySQL: User 'hatime' not found in Django DB!")
        print("   Found users:", [u.username for u in User.objects.all()])
        return

    target_user = users.first()
    print(f"✅ MySQL: Found User '{target_user.username}' (ID: {target_user.id})")
    
    # Find orders for this user
    orders = Commande.objects.filter(client=target_user).order_by('-date_commande')
    if not orders.exists():
        print(f"❌ MySQL: No orders found for '{target_user.username}'")
        return

    print(f"✅ MySQL: Found {orders.count()} orders.")
    
    last_order = orders.first()
    print(f"   Processing valid order #{last_order.id} from {last_order.date_commande}")
    
    lines = LigneCommande.objects.filter(commande=last_order)
    print(f"   Items: {[l.produit.nom for l in lines]}")
    
    # 2. Force Sync
    print("   >> Triggering Sync...")
    for l in lines:
        try:
            print(f"      Syncing product: {l.produit.nom}...")
            sync_purchase_and_relationships(sender=LigneCommande, instance=l, created=True)
            print("      ✅ OK.")
        except Exception as e:
            print(f"      ❌ Failed: {e}")

if __name__ == '__main__':
    force_sync_hatime()
