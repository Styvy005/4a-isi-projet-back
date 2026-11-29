# Produits: read pour tous, write pour les administrateurs

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import delete, select

from db.models import Product, ProductCreate, ProductRead, ProductUpdate

from ..deps import SessionDep

router = APIRouter(prefix="/products", tags=["Produits"])

@router.get("", response_model=list[ProductRead], summary="Lister les produits")
def lister(session: SessionDep, disponibles: bool = False):
    requete = select(Product)
    if disponibles:
        requete = requete.where(Product.is_available == True, Product.stock > 0)
    return session.exec(requete).all()

@router.get("/{product_id}", response_model=ProductRead, summary="Un produit")
def lire(product_id: int, session: SessionDep):
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    return product






