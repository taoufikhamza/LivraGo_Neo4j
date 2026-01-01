import os
import django
import urllib.request
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from livrago.models import Produit

def fetch_debug():
    # 1. Find ID of Lait
    lait = Produit.objects.filter(nom__icontains="Lait entier").first()
    if not lait:
        print("Lait not found in DB")
        return
    
    print(f"Lait ID: {lait.id}")
    url = f"http://127.0.0.1:8000/api/produit/{lait.id}/"
    
    print(f"Fetching {url}...")
    try:
        with urllib.request.urlopen(url) as response:
            print(f"Status Code: {response.getcode()}")
            data = json.loads(response.read().decode())
            print("Recos in JSON response:")
            recos = data.get('recommendations', [])
            for rec in recos:
                print(f" - {rec.get('nom')} (Score: {rec.get('score')})")
            
    except Exception as e:
        print(f"Error fetching: {e}")

if __name__ == '__main__':
    fetch_debug()
