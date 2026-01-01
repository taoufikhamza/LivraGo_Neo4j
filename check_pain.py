import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import Produit

def check_pain():
    name_search = "Pain au chocolat"
    print(f"Searching MySQL for '{name_search}'...")
    products = Produit.objects.filter(nom__icontains=name_search)
    if not products:
        print("❌ 'Pain au chocolat' NOT found in MySQL")
    else:
        for p in products:
            print(f"Found: '{p.nom}'")
            print(f"Bytes: {p.nom.encode('utf-8')}")

if __name__ == '__main__':
    check_pain()
