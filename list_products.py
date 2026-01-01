
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from livrago.models import Produit

def list_products():
    print("MySQL Products:")
    for p in Produit.objects.all():
        print(f" - '{p.nom}' (Category: {p.categorie})")

if __name__ == "__main__":
    list_products()
