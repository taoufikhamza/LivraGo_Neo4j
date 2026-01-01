import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import LigneCommande

def check_who_bought_haggen():
    # Chercher la commande avec Häagen-Dazs
    lines = LigneCommande.objects.filter(produit__nom__icontains="Häagen-Dazs")
    print(f"--- Enquêtes : Qui a acheté des glaces ? ---")
    if not lines:
        print("❌ Personne n'a trouvé de commande Häagen-Dazs.")
    else:
        for l in lines:
            print(f"✅ Commande #{l.commande.id} par : '{l.commande.client.username}' (ID: {l.commande.client.id})")
            print(f"   Date: {l.commande.date_commande}")

if __name__ == '__main__':
    check_who_bought_haggen()
