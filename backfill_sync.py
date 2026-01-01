import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import LigneCommande, User
from livrago.signals import sync_purchase_and_relationships

def backfill_last_user():
    # Récupérer les 5 derniers utilisateurs (pour couvrir hamza, test_new, etc.)
    users = User.objects.order_by('-id')[:5]
    print(f"Backfilling purchases for last {len(users)} users...")

    for user in users:
        print(f"--- User: {user.username} ---")
        lignes = LigneCommande.objects.filter(commande__client=user)
        print(f"Found {lignes.count()} purchase lines.")

        for ligne in lignes:
            try:
                # Manually trigger signal logic
                sync_purchase_and_relationships(sender=LigneCommande, instance=ligne, created=True)
                print(f"✅ Synced: {ligne.produit.nom}")
            except Exception as e:
                print(f"❌ Error syncing {ligne.produit.nom}: {e}")
    
    print("✅ Synchronisation terminée.")

if __name__ == '__main__':
    backfill_last_user()
