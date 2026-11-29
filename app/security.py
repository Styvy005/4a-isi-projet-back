import secrets
import os
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone

SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
ALGORITHM = "HS256"
DUREE_JETON = timedelta(minutes=60)


def hasher(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode(), bcrypt.gensalt()).decode()

def verifier(mot_de_passe: str, empreinte: str) -> bool:
    return bcrypt.checkpw(mot_de_passe.encode(), empreinte.encode())

def generer_mot_de_passe() -> str:
    # 12 caractères au hasard avec secrets
    return secrets.token_urlsafe(9)

def creer_jeton(user_id: int) -> str:
    fin = datetime.now(timezone.utc) + DUREE_JETON
    contenu = {"sub": str(user_id), "exp": fin}
    return jwt.encode(contenu, SECRET_KEY, algorithm=ALGORITHM)

def lire_jeton(jeton: str) -> int | None:
    try:
        contenu = jwt.decode(jeton, SECRET_KEY, algorithms=[ALGORITHM])
        return int(contenu["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None