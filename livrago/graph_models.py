from django_neomodel import DjangoNode
from neomodel import StringProperty, FloatProperty, IntegerProperty, UniqueIdProperty, RelationshipTo, DateTimeProperty, StructuredRel

class CategoryNode(DjangoNode):
    uid = UniqueIdProperty()
    name = StringProperty(unique_index=True)
    
    class Meta:
        app_label = 'livrago'

    def __str__(self):
        return self.name

    def __str__(self):
        return self.username

class PurchaseRel(StructuredRel):
    """
    Relation explicite (Client)-[:ACHETE]->(Produit)
    Stocke les details de la transaction.
    """
    date = DateTimeProperty(default_now=True)
    quantite = IntegerProperty(default=1)

class UserNode(DjangoNode):
    uid = UniqueIdProperty()
    username = StringProperty(unique_index=True)
    role = StringProperty() # 'client', 'livreur', 'admin'
    latitude = FloatProperty()
    longitude = FloatProperty()
    is_available = IntegerProperty(default=1) # 1=True, 0=False
    
    # Relation vers Produit
    purchased = RelationshipTo('ProductNode', 'ACHETE', model=PurchaseRel)

    class Meta:
        app_label = 'livrago'

    def __str__(self):
        return self.username

class ProductNode(DjangoNode):
    """
    Exemple de modele Graph pour un produit.
    Cet objet sera stocke dans Neo4j.
    """
    uid = UniqueIdProperty()
    name = StringProperty(unique_index=True, required=True)
    price = FloatProperty()
    stock = IntegerProperty(default=0)
    image_url = StringProperty()
    description = StringProperty()
    category = RelationshipTo(CategoryNode, 'BELONGS_TO')
    bought_with = RelationshipTo('ProductNode', 'BOUGHT_WITH')

    class Meta:
        app_label = 'livrago'

    def __str__(self):
        return self.name
