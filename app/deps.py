# Dependances partagees par les routes : ce que FastAPI prepare AVANT d'appeler une route
# (une session ouverte vers la base, l'utilisateur connecte, un administrateur)

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from db.models import User, UserRole
from .database import get_session
from .security import lire_jeton

# Une route qui demande "session: SessionDep" reçoit une session ouverte
# Annotated[Session, Depends(get_session)] veut dire : "c'est une Session, et pour l'obtenir, appelle get_session"
SessionDep = Annotated[Session, Depends(get_session)]

# Dit a FastAPI où l'on obtient un jeton (la route de connexion)
# oauth2 va lire l'en-tete "Authorization: Bearer <jeton>" de chaque requete qui en a besoin
# (s'il n'y a pas d'en-tete, FastAPI repond 401 tout seul)
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def utilisateur_courant(session: SessionDep, jeton: Annotated[str, Depends(oauth2)]) -> User:
    # Retrouve qui envoie la requete a partir de son jeton
    user_id = lire_jeton(jeton)                                  # None si le jeton est faux ou expire
    user = session.get(User, user_id) if user_id else None       # cherche le compte par son id
    if user is None:
        # 401 = pas authentifie : il faut se (re)connecter
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Jeton invalide ou expire",
                            headers={"WWW-Authenticate": "Bearer"})
    if user.is_blocked:
        # 403 = interdit : le jeton est bon, mais le compte a ete bloque depuis
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte bloque")
    return user


def admin_courant(user: Annotated[User, Depends(utilisateur_courant)]) -> User:
    # D'abord utilisateur_courant (connecte ?), puis on verifie qu'il est administrateur
    if user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Reserve aux administrateurs")
    return user


# Raccourcis a mettre dans les routes :
# "user: UserDep"  -> la route n'accepte que quelqu'un de connecte
# "_: AdminDep"    -> la route n'accepte qu'un administrateur
UserDep = Annotated[User, Depends(utilisateur_courant)]
AdminDep = Annotated[User, Depends(admin_courant)]
