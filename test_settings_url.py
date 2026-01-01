import os
import django
from neomodel import config, db
from neo4j import GraphDatabase

# Set settings to core.settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
# Do NOT call django.setup() to avoid running apps.py manual injection if possible
# But we need settings loaded.
from django.conf import settings

def check_url():
    if not settings.configured:
        django.conf.settings.configure()
        
    url = getattr(settings, 'NEO4J_BOLT_URL', 'Not Set')
    print(f"URL from settings: {url}")
    
    config.DATABASE_URL = url
    print("Attempting connection via neomodel default...")
    
    try:
        # Force neomodel to connect
        db.set_connection(url)
        db.driver.verify_connectivity()
        print("✅ Connection SUCCESS via settings URL.")
    except Exception as e:
        print(f"❌ Connection FAILED via settings URL: {e}")

if __name__ == '__main__':
    check_url()
