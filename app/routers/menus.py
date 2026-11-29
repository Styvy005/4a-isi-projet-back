
from datetime import date
from fastapi import APIRouter, HTTPException, status
from sqlmodel import select
from db.models import Menu
from ..deps import SessionDep
from ..schemas import MenuDetail, MenuProduitLu

router = APIRouter(prefix="/menus", tags=["Menus"])

def detail(menu: Menu) -> MenuDetail:
    products = [
        MenuProduitLu(product_id=mp.product_id, name=mp.product.name, quantity=mp.quantity) 
        for mp in menu.menu_products
    ]
    return MenuDetail(**menu.model_dump(), products=products)

@router.get("", response_model=list[MenuDetail], summary="Les menus, ou ceux d'un jour")
def lister(session: SessionDep, jour: date | None = None):
    requete = select(Menu)
    if jour is not None:
        requete = requete.where(
            Menu.is_active == True,
            Menu.start_date <= jour,
            Menu.end_date >= jour,
        )
    return [detail(m) for m in session.exec(requete).all()]


