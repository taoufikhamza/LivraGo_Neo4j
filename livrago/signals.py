from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.conf import settings
from .models import Produit, LigneCommande, User
from .graph_models import ProductNode, CategoryNode, UserNode

@receiver(post_save, sender=Produit)
def sync_product_to_neo4j(sender, instance, created, **kwargs):
    """
    Synchronise le produit MySQL vers Neo4j a chaque sauvegarde.
    """
    try:
        # 1. Gestion de la categorie
        category_name = instance.categorie if instance.categorie else "Non classé"
        category_node = CategoryNode.nodes.first_or_none(name=category_name)
        if not category_node:
            category_node = CategoryNode(name=category_name).save()

        # 2. Gestion du produit
        product_node = ProductNode.nodes.first_or_none(name=instance.nom)
        if not product_node:
            product_node = ProductNode(name=instance.nom)
        
        # Mise a jour des champs
        product_node.price = float(instance.prix)
        product_node.stock = instance.quantite
        if instance.image:
            product_node.image_url = instance.image.url
        product_node.save()

        # 3. Relation (On connecte toujours, neomodel gere les doublons de relation si definis, 
        # mais ici on veut s'assurer qu'il est bien connecte a la bonne categorie)
        # Note: Pour etre propre, on pourrait deconnecter les anciennes categories, 
        # mais supposons une seule categorie principale pour l'instant.
        if not product_node.category.is_connected(category_node):
            product_node.category.connect(category_node)
            
        print(f"[Sync] Produit '{instance.nom}' synchronisé avec Neo4j.")

    except Exception as e:
        print(f"[Sync Error] Impossible de synchroniser '{instance.nom}': {e}")

@receiver(post_delete, sender=Produit)
def delete_product_from_neo4j(sender, instance, **kwargs):
    """
    Supprime le noeud Neo4j quand le produit MySQL est supprime.
    """
    try:
        product_node = ProductNode.nodes.first_or_none(name=instance.nom)
        if product_node:
            product_node.delete()
            print(f"[Sync] Produit '{instance.nom}' supprimé de Neo4j.")
    except Exception as e:
        print(f"[Sync Error] Erreur lors de la suppression de '{instance.nom}': {e}")
        print(f"[Sync Error] Erreur lors de la suppression de '{instance.nom}': {e}")

@receiver(post_save, sender=User)
def sync_user_to_neo4j(sender, instance, created, **kwargs):
    """
    Synchronise le Client MySQL vers Neo4j.
    """
    try:
        if instance.role != 'client': # On ne synchronise que les clients pour l'instant
            return

        user_node = UserNode.nodes.first_or_none(username=instance.username)
        if not user_node:
            user_node = UserNode(username=instance.username)
        
        user_node.role = instance.role
        user_node.save()
        print(f"[Sync] Client '{instance.username}' synchronisé avec Neo4j.")

    except Exception as e:
        print(f"[Sync Error] Impossible de synchroniser le client '{instance.username}': {e}")

from neo4j import GraphDatabase

def get_neo4j_session():
    # Use explicit credentials directly to bypass global config issues
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "P@ssw0rd"))
    return driver

@receiver(post_save, sender=LigneCommande)
def sync_purchase_and_relationships(sender, instance, created, **kwargs):
    """
    Gère les relations Neo4j lors d'un achat via Driver Direct (Raw Cypher).
    Bypass total de neomodel pour éviter les erreurs d'auth.
    Utilise MERGE pour créer les Produits/Catégories manquants à la volée.
    """
    if created:
        driver = None
        try:
            # Récupération des données MySQL
            prod = instance.produit
            current_product_name = prod.nom
            price = float(prod.prix)
            stock = prod.quantite
            img_url = prod.image.url if prod.image else ""
            cat_name = prod.categorie if prod.categorie else "Non classé"
            
            username = instance.commande.client.username
            date_cmd = instance.commande.date_commande.isoformat() if instance.commande.date_commande else "now"
            
            driver = get_neo4j_session()
            with driver.session() as session:
                # UNE SEULE GROSSE REQUETE "UPSERT" pour tout garantir
                query = """
                // 1. User
                MERGE (u:UserNode {username: $username})
                ON CREATE SET u.role='client'
                
                // 2. Category
                MERGE (c:CategoryNode {name: $cat_name})
                
                // 3. Product (le crée s'il manque)
                MERGE (p:ProductNode {name: $p_name})
                SET p.price = $price, p.stock = $stock
                // On ne set l'image que si elle n'est pas vide ou si on veut maj
                FOREACH (_ IN CASE WHEN $img <> "" THEN [1] ELSE [] END | SET p.image_url = $img)
                
                // 4. Lier Produit -> Categorie
                MERGE (p)-[:BELONGS_TO]->(c)
                
                // 5. Relation ACHETE
                MERGE (u)-[r:ACHETE]->(p)
                ON CREATE SET r.quantite=$q, r.date=$d, r.created_at=datetime()
                """
                
                session.run(query, 
                            username=username, 
                            cat_name=cat_name,
                            p_name=current_product_name,
                            price=price,
                            stock=stock,
                            img=img_url,
                            q=instance.quantite,
                            d=date_cmd)
                
                print(f"[Neo4j Direct] Achat enregistré (avec Auto-Creation): {username} -> {current_product_name}")

                # 6. Co-achats product <-> product
                other_lines = LigneCommande.objects.filter(commande=instance.commande).exclude(id=instance.id)
                for line in other_lines:
                    other_name = line.produit.nom
                    # On assume que l'autre produit sera traité par son propre signal ou existe déjà.
                    # Pour être sûr, on fait un MERGE simple sur le nom de l'autre produit
                    session.run("""
                        MATCH (p1:ProductNode {name: $p1})
                        MERGE (p2:ProductNode {name: $p2})
                        MERGE (p1)-[:BOUGHT_WITH]-(p2)
                    """, p1=current_product_name, p2=other_name)
                    print(f"[Neo4j Direct] Relation co-achat: {current_product_name} <-> {other_name}")

        except Exception as e:
            msg = f"[Neo4j Error] Erreur lors de la synchro achat (Cypher): {e}"
            print(msg)
            with open('signal_debug.log', 'a', encoding='utf-8') as f:
                f.write(msg + "\n")
        finally:
            if driver:
                driver.close()
