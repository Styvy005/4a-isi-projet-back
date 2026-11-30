# Menus : un ensemble de produits, valable un jour (DAY) ou une semaine (WEEK)

from datetime import date
from fastapi import APIRouter, HTTPException, status
from sqlmodel import select
from db.models import Menu, MenuCreate, MenuProduct, Product
from ..deps import AdminDep, SessionDep
from ..schemas import MenuDetail, MenuProduitLu, MenuUpdate

# Toutes les routes de ce fichier commencent par /api/menus
router = APIRouter(prefix="/menus", tags=["Menus"])

def detail(menu: Menu) -> MenuDetail:
    # Transforme un menu de la base en reponse complete : le menu + la liste de ses produits
    # menu.menu_products : les lignes de la table MENU_PRODUCTS de ce menu (relation definie dans models.py)
    products = [
        MenuProduitLu(product_id=mp.product_id, name=mp.product.name, quantity=mp.quantity)
        for mp in menu.menu_products
    ]
    # menu.model_dump() donne les champs du menu en dictionnaire, ** les passe un par un a MenuDetail
    return MenuDetail(**menu.model_dump(), products=products)

def charger(session, menu_id: int) -> Menu:
    # Cherche un menu par son id, ou arrete la requete avec un 404 s'il n'existe pas
    menu = session.get(Menu, menu_id)
    if menu is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu introuvable")
    return menu

# GET /api/menus : tous les menus
# ?jour=2026-12-01 : seulement les menus actifs servis ce jour-la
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

# GET /api/menus/1 : un menu et ses produits
@router.get("/{menu_id}", response_model=MenuDetail, summary="Un menu et ses produits")
def lire(menu_id: int, session: SessionDep):
    return detail(charger(session, menu_id))


# --- Routes reservees aux administrateurs ---

# POST /api/menus : creer un menu avec ses produits
# Le client envoie par exemple {"name": "...", "availability_type": "DAY", "start_date": "...",
#                                "end_date": "...", "products": [{"product_id": 1, "quantity": 1}]}
@router.post("", response_model=MenuDetail, status_code=201, summary="Creer un menu (admin)")
def creer(data: MenuCreate, session: SessionDep, _: AdminDep):
    if data.end_date < data.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "end_date avant start_date")
    # On cree le menu sans "products" (ce n'est pas une colonne de la table MENUS)
    menu = Menu.model_validate(data.model_dump(exclude={"products"}))
    # Puis une ligne MENU_PRODUCTS par produit du menu
    for ligne in data.products:
        if session.get(Product, ligne.product_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Produit {ligne.product_id} introuvable")
        menu.menu_products.append(MenuProduct(product_id=ligne.product_id, quantity=ligne.quantity))
    # Un seul commit : le menu et ses lignes sont enregistres ensemble
    session.add(menu)
    session.commit()
    session.refresh(menu)
    return detail(menu)

# PATCH /api/menus/1 : changer le nom, les dates, le type, ou l'activer / le desactiver
@router.patch("/{menu_id}", response_model=MenuDetail, summary="Modifier un menu (admin)")
def modifier(menu_id: int, data: MenuUpdate, session: SessionDep, _: AdminDep):
    menu = charger(session, menu_id)
    # Seuls les champs envoyes par le client changent (exclude_unset=True)
    menu.sqlmodel_update(data.model_dump(exclude_unset=True))
    if menu.end_date < menu.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "end_date avant start_date")
    session.add(menu)
    session.commit()
    session.refresh(menu)
    return detail(menu)

# DELETE /api/menus/1 : supprimer un menu
@router.delete("/{menu_id}", status_code=204, summary="Supprimer un menu (admin)")
def supprimer(menu_id: int, session: SessionDep, _: AdminDep):
    # La cascade de models.py supprime aussi ses lignes MENU_PRODUCTS (pas les produits eux-memes)
    session.delete(charger(session, menu_id))
    session.commit()
