# Gestion des comptes par l'administrateur : voir tous les comptes, bloquer ou debloquer

from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from db.models import User, UserRead
from ..deps import AdminDep, SessionDep
from ..schemas import Blocage

# Toutes les routes de ce fichier commencent par /api/users
router = APIRouter(prefix="/users", tags=["Administration"])

# GET /api/users : tous les comptes, par ordre alphabetique (sans les mots de passe grace a UserRead)
@router.get("", response_model=list[UserRead], summary="Tous les comptes (admin)")
def lister(session: SessionDep, _: AdminDep):
    return session.exec(select(User).order_by(User.username)).all()

# PATCH /api/users/4/block : bloquer {"is_blocked": true} ou debloquer {"is_blocked": false}
# Ici on garde l'admin dans "admin" (et pas "_") car on en a besoin pour la verification plus bas
@router.patch("/{user_id}/block", response_model=UserRead, summary="Bloquer ou debloquer (admin)")
def bloquer(user_id: int, data: Blocage, session: SessionDep, admin: AdminDep):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Compte introuvable")
    # Un admin ne peut pas se bloquer lui-meme (sinon plus personne pour le debloquer)
    if user.id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Impossible de se bloquer soi-meme")
    # Un compte bloque ne peut plus se connecter ni commander (deps.py et le trigger de la base)
    user.is_blocked = data.is_blocked
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
