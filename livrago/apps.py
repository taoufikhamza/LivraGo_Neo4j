from django.apps import AppConfig


class LivragoConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'livrago'

    def ready(self):
        import livrago.signals
        from neomodel import config, db
        from neomodel import db
        from neo4j import GraphDatabase
        
        # Bypass URL parsing issues by creating driver manually
        try:
             driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
             driver.verify_connectivity()
             db.driver = driver
             print("Neo4j Driver manually injected and connectivity VERIFIED.")
             with open('startup_debug.log', 'a') as f:
                 f.write("Neo4j Driver VERIFIED at startup.\n")
        except Exception as e:
             print(f"Error injecting driver or verifying connectivity: {e}")
             with open('startup_debug.log', 'a') as f:
                 f.write(f"Startup Error: {e}\n")
