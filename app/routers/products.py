# Produits: read pour tous, write pour les administrateurs

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import delete, select

from db.models import Product, ProductCreate, ProductRead, ProductUpdate

from ..deps import AdminDep, SessionDep

# Toutes les routes de ce fichier commencent par /api/products
router = APIRouter(prefix="/products", tags=["Produits"])

# GET /api/products : la liste des produits
# ?disponibles=true : seulement ceux qu'on peut commander (disponibles et en stock)
@router.get("", response_model=list[ProductRead], summary="Lister les produits")
def lister(session: SessionDep, disponibles: bool = False):
    requete = select(Product)
    if disponibles:
        requete = requete.where(Product.is_available == True, Product.stock > 0)
    return session.exec(requete).all()

# GET /api/products/3 : un seul produit, 404 s'il n'existe pas
@router.get("/{product_id}", response_model=ProductRead, summary="Un produit")
def lire(product_id: int, session: SessionDep):
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    return product


# --- Routes reservees aux administrateurs ---
# "_: AdminDep" : FastAPI verifie le jeton et le role ADMIN avant d'entrer (sinon 401 ou 403)
# On l'appelle "_" parce qu'on n'a pas besoin de l'admin dans la fonction, juste de la verification

# POST /api/products : creer un produit
@router.post("", response_model=ProductRead, status_code=201, summary="Creer un produit (admin)")
def creer(data: ProductCreate, session: SessionDep, _: AdminDep):
    # model_validate : transforme les donnees recues (ProductCreate) en vraie ligne de la table Product
    product = Product.model_validate(data)
    session.add(product)
    session.commit()
    session.refresh(product)   # recupere l'id donne par la base
    return product

# PATCH /api/products/3 : modifier seulement les champs envoyes (ex: {"stock": 10})
@router.patch("/{product_id}", response_model=ProductRead, summary="Modifier un produit (admin)")
def modifier(product_id: int, data: ProductUpdate, session: SessionDep, _: AdminDep):
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    # exclude_unset=True : on ne garde que les champs que le client a vraiment envoyes
    # sqlmodel_update : recopie ces champs dans le produit
    product.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(product)
    session.commit()
    session.refresh(product)
    return product

# DELETE /api/products/3 : supprimer un produit
@router.delete("/{product_id}", status_code=204, summary="Supprimer un produit (admin)")
def supprimer(product_id: int, session: SessionDep, _: AdminDep):
    if session.get(Product, product_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    try:
        # On laisse SQLite faire le travail (regles de schema.sql) :
        # - le produit disparait aussi des menus (ON DELETE CASCADE)
        # - mais la base refuse s'il est deja dans une commande (ON DELETE RESTRICT)
        session.exec(delete(Product).where(Product.id == product_id))
        session.commit()
    except IntegrityError:
        # La base a refuse : on annule (rollback) et on explique pourquoi (409 = conflit)
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Produit deja commande : passe-le plutot indisponible")
