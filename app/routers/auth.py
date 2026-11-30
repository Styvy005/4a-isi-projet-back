# Les comptes : creer un compte, se connecter, voir son profil, changer son mot de passe

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select

from db.models import PasswordChange, User, UserCreateResponse, UserRead
from ..deps import SessionDep, UserDep
from ..schemas import Inscription, Token
from ..security import creer_jeton, generer_mot_de_passe, hasher, verifier

# Toutes les routes de ce fichier commencent par /api/auth
router = APIRouter(prefix="/auth", tags=["Comptes"])


# POST /api/auth/register : le client envoie {"username": "..."}
# status_code=201 : "cree", le code HTTP habituel quand on ajoute quelque chose
# response_model : ce que le client recoit (le compte + le mot de passe genere)
@router.post("/register", response_model=UserCreateResponse, status_code=201, summary="Creer un compte (mot de passe est donne une seule fois)")
def inscrire(data: Inscription, session: SessionDep):
    # Cherche si un compte porte deja ce nom
    deja = session.exec(select(User).where(User.username == data.username)).first()
    if deja:
        # 409 = conflit : le nom est deja pris, on arrete tout ici
        raise HTTPException(status.HTTP_409_CONFLICT, "Nom d'utilisateur deja pris")

    # Le serveur choisit le mot de passe, et on ne garde que son empreinte (hash) dans la base
    mot_de_passe = generer_mot_de_passe()
    user = User(username=data.username, password_hash=hasher(mot_de_passe))

    session.add(user)      # prepare l'ajout du compte
    session.commit()       # ecrit vraiment dans la base
    session.refresh(user)  # relit le compte pour recuperer ce que la base a rempli (id, date)

    # Le mot de passe en clair n'existe que dans cette reponse
    # user.model_dump() transforme le compte en dictionnaire, ** le deballe en parametres
    return UserCreateResponse(**user.model_dump(), generated_password=mot_de_passe)


# POST /api/auth/login : le client envoie un formulaire avec username et password
# OAuth2PasswordRequestForm lit ce formulaire pour nous (c'est aussi ce qu'utilise le bouton Authorize de /docs)
# Depends() : FastAPI remplit "form" tout seul avant d'appeler la fonction
@router.post("/login", response_model=Token, summary="Se connecter")
def connexion(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep):
    # Cherche le compte qui a ce nom
    user = session.exec(select(User).where(User.username == form.username)).first()

    # Compte inconnu OU mauvais mot de passe : meme reponse, pour ne pas aider quelqu'un qui devine
    if user is None or not verifier(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants incorrects")

    # 403 = interdit : le compte existe mais l'admin l'a bloque
    if user.is_blocked:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte bloque")

    # Tout est bon : on donne un jeton qui prouve qui il est pendant 60 minutes
    return Token(access_token=creer_jeton(user.id))


# GET /api/auth/me : "qui suis-je ?"
# user: UserDep -> FastAPI lit le jeton et retrouve le compte avant d'entrer ici (sinon 401 ou 403)
# response_model=UserRead : on renvoie le compte SANS le password_hash
@router.get("/me", response_model=UserRead, summary="Qui suis-je ?")
def moi(user: UserDep):
    return user


# PATCH /api/auth/me/password : changer son mot de passe (il faut etre connecte)
# Le client envoie {"old_password": "...", "new_password": "..."}
# status_code=204 : "fait, rien a renvoyer"
@router.patch("/me/password", status_code=204, summary="Changer son mot de passe")
def changer_mot_de_passe(data: PasswordChange, user: UserDep, session: SessionDep):
    # On verifie l'ancien mot de passe, pour qu'un jeton vole ne suffise pas a changer le mot de passe
    if not verifier(data.old_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ancien mot de passe incorrect")
    if len(data.new_password) < 8:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "8 caracteres minimum")
    # On remplace l'empreinte, jamais le mot de passe en clair
    user.password_hash = hasher(data.new_password)
    session.add(user)
    session.commit()
