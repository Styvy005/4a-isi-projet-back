# Commandes : un utilisateur connecte reserve des produits et des menus, pour un jour de retrait

from collections import defaultdict
from datetime import date, datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from db.models import Menu, Order, OrderItem, OrderRead, OrderStatus, Product
from ..deps import AdminDep, SessionDep, UserDep
from ..schemas import ChangementStatut, Commande

# Toutes les routes de ce fichier commencent par /api/orders
router = APIRouter(prefix="/orders", tags=["Commandes"])


# POST /api/orders : passer une commande (il faut etre connecte)
# Le client envoie par exemple :
# {"pickup_date": "2026-12-01", "items": [{"product_id": 1, "quantity": 2}], "menus": [{"menu_id": 1, "quantity": 1}]}
@router.post("", response_model=OrderRead, status_code=201, summary="Passer une commande")
def commander(data: Commande, user: UserDep, session: SessionDep):
    if data.pickup_date < date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Date de retrait deja passee")

    # 1. On compte combien il faut de chaque produit
    # defaultdict(int) : un dictionnaire ou un produit pas encore vu vaut 0 (pratique pour additionner)
    quantites = defaultdict(int)
    for ligne in data.items:
        quantites[ligne.product_id] += ligne.quantity
    # Un menu est remplace par ses produits (la table ORDER_ITEMS ne connait que des produits)
    for ligne in data.menus:
        menu = session.get(Menu, ligne.menu_id)
        if menu is None or not menu.is_active:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Menu {ligne.menu_id} indisponible")
        if not (menu.start_date <= data.pickup_date <= menu.end_date):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Le menu {menu.name} n'est pas servi ce jour")
        for mp in menu.menu_products:
            quantites[mp.product_id] += mp.quantity * ligne.quantity
    if not quantites:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Commande vide")

    # 2. On prepare la commande et ses lignes
    # created_at est donne ici car Order.created_at (ligne 130 de db/models.py) n'a pas encore de fuseau horaire
    commande = Order(user_id=user.id, pickup_date=data.pickup_date, created_at=datetime.now(timezone.utc))
    for product_id, quantite in quantites.items():
        produit = session.get(Product, product_id)
        if produit is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Produit {product_id} introuvable")
        # unit_price : on fige le prix du moment, pour que la commande ne change pas si le prix change plus tard
        commande.items.append(OrderItem(product_id=product_id, quantity=quantite, unit_price=produit.price))

    # 3. On enregistre tout d'un coup (une seule transaction)
    session.add(commande)
    try:
        session.commit()
    except IntegrityError as erreur:
        # Les triggers de la base refusent la commande : compte bloque, jour ferme, ou stock insuffisant
        # rollback : rien n'est ecrit, et on renvoie le message du trigger au client (409 = conflit)
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(erreur.orig))
    session.refresh(commande)
    return commande


# GET /api/orders/me : mes commandes, de la plus proche a la plus lointaine
@router.get("/me", response_model=list[OrderRead], summary="Mes commandes")
def mes_commandes(user: UserDep, session: SessionDep):
    requete = select(Order).where(Order.user_id == user.id).order_by(Order.pickup_date)
    return session.exec(requete).all()


# PATCH /api/orders/5/cancel : annuler une de mes commandes encore reservee
@router.patch("/{order_id}/cancel", response_model=OrderRead, summary="Annuler ma commande")
def annuler(order_id: int, user: UserDep, session: SessionDep):
    commande = session.get(Order, order_id)
    # La commande d'un autre est traitee comme inexistante (on ne dit pas qu'elle existe)
    if commande is None or commande.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Commande introuvable")
    if commande.status != OrderStatus.RESERVED:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Seule une commande RESERVED peut etre annulee")
    # En passant a CANCELLED, un trigger de la base remet les produits en stock
    commande.status = OrderStatus.CANCELLED
    session.add(commande)
    session.commit()
    session.refresh(commande)
    return commande


# --- Routes reservees aux administrateurs ---

# GET /api/orders : toutes les commandes, ou ?jour=2026-12-01 pour celles a retirer ce jour-la
@router.get("", response_model=list[OrderRead], summary="Toutes les commandes (admin)")
def toutes(session: SessionDep, _: AdminDep, jour: date | None = None):
    requete = select(Order).order_by(Order.pickup_date)
    if jour is not None:
        requete = requete.where(Order.pickup_date == jour)
    return session.exec(requete).all()


# PATCH /api/orders/5/status : l'admin note que la commande est retiree (COMPLETED),
# pas venue chercher (NO_SHOW) ou annulee (CANCELLED, le trigger remet alors le stock)
@router.patch("/{order_id}/status", response_model=OrderRead, summary="Changer le statut (admin)")
def changer_statut(order_id: int, data: ChangementStatut, session: SessionDep, _: AdminDep):
    commande = session.get(Order, order_id)
    if commande is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Commande introuvable")
    commande.status = data.status
    session.add(commande)
    session.commit()
    session.refresh(commande)
    return commande
