# Jours de fermeture de la cafeteria : visibles par tous, geres par les administrateurs
# (le trigger de la base refuse toute commande a retirer un jour ferme)

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from db.models import ClosureDay, ClosureDayCreate, ClosureDayRead
from ..deps import AdminDep, SessionDep

# Toutes les routes de ce fichier commencent par /api/closures
router = APIRouter(prefix="/closures", tags=["Fermetures"])

# GET /api/closures : les jours de fermeture, du plus proche au plus lointain
@router.get("", response_model=list[ClosureDayRead], summary="Jours de fermeture")
def lister(session: SessionDep):
    return session.exec(select(ClosureDay).order_by(ClosureDay.closure_date)).all()

# POST /api/closures : fermer un jour, le client envoie {"closure_date": "2026-12-24", "reason": "..."}
@router.post("", response_model=ClosureDayRead, status_code=201, summary="Fermer un jour (admin)")
def creer(data: ClosureDayCreate, session: SessionDep, _: AdminDep):
    jour = ClosureDay.model_validate(data)
    session.add(jour)
    try:
        session.commit()
    except IntegrityError:
        # closure_date est UNIQUE dans schema.sql : la base refuse un jour deja ferme
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce jour est deja ferme")
    session.refresh(jour)
    return jour

# DELETE /api/closures/2 : rouvrir un jour
@router.delete("/{closure_id}", status_code=204, summary="Rouvrir un jour (admin)")
def supprimer(closure_id: int, session: SessionDep, _: AdminDep):
    jour = session.get(ClosureDay, closure_id)
    if jour is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Jour introuvable")
    session.delete(jour)
    session.commit()
