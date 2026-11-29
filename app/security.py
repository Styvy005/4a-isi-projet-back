import secrets
import bcrypt

def hasher(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode(), bcrypt.gensalt()).decode()

def verifier(mot_de_passe: str, empreinte: str) -> bool:
    return bcrypt.checkpw(mot_de_passe.encode(), empreinte.encode())

def generer_mot_de_passe() -> str:
    # 12 caractères au hasard avec secrets
    return secrets.token_urlsafe(9)