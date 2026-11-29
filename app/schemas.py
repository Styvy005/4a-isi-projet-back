from typing import List 
from sqlmodel import SQLModel
from db.models import MenuRead

class MenuProduitLu(SQLModel):
    product_id: int
    name: str
    quantity: int

class MenuDetail(MenuRead):
    products: List[MenuProduitLu] = []
