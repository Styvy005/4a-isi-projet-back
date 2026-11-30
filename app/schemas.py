# Les formes de donnees qui manquent dans db/models.py (ce que le client envoie ou recoit)
from typing import List 
from sqlmodel import SQLModel, Field
from db.models import MenuRead

class MenuProduitLu(SQLModel):
    product_id: int
    name: str
    quantity: int

class MenuDetail(MenuRead):
    products: List[MenuProduitLu] = []

# Ce que le client envoie pour s'inscrire : juste un nom de 3 a 30 caracteres
# (si le nom est trop court ou trop long, FastAPI repond 422 tout seul)
class Inscription(SQLModel):
    username: str = Field(min_length=3, max_length=30)

# Ce que le client recoit apres une connexion reussie
# access_token : le jeton a renvoyer ensuite dans l'en-tete "Authorization: Bearer <jeton>"
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"
