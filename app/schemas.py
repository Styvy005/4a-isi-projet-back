# Les formes de donnees qui manquent dans db/models.py (ce que le client envoie ou recoit)
from datetime import date
from typing import List, Optional
from sqlmodel import SQLModel, Field
from db.models import AvailabilityType, MenuRead

# Un produit dans la reponse d'un menu : son id, son nom et combien il y en a dans le menu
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

# Ce que l'admin envoie pour modifier un menu : tous les champs sont facultatifs (None = "je ne change pas")
class MenuUpdate(SQLModel):
    name: Optional[str] = None
    description: Optional[str] = None
    availability_type: Optional[AvailabilityType] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None

# Ce que l'admin envoie pour bloquer (true) ou debloquer (false) un compte
class Blocage(SQLModel):
    is_blocked: bool
