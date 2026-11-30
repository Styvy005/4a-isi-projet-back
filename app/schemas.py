# Les formes de donnees qui manquent dans db/models.py (ce que le client envoie ou recoit)
from datetime import date
from typing import List, Optional
from sqlmodel import SQLModel, Field
from db.models import AvailabilityType, MenuRead, OrderItemCreate, OrderStatus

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

# Un menu dans une commande : lequel et combien de fois
class MenuCommande(SQLModel):
    menu_id: int
    quantity: int = Field(default=1, gt=0)

# Ce que le client envoie pour commander : le jour de retrait, des produits et/ou des menus
# (comme OrderCreate de db/models.py, avec les menus en plus)
class Commande(SQLModel):
    pickup_date: date
    items: List[OrderItemCreate] = []
    menus: List[MenuCommande] = []

# Ce que l'admin envoie pour changer le statut d'une commande, ex: {"status": "COMPLETED"}
# (RESERVED, COMPLETED, NO_SHOW ou CANCELLED, toute autre valeur donne un 422)
class ChangementStatut(SQLModel):
    status: OrderStatus
