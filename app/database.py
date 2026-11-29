# Connexion a la base SQLite construite depuis le depot db

import os
from pathlib import Path

from sqlalchemy import event
from sqlmodel import Session, create_engine

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", ROOT / "data" / "Pol-eat-heck.db"))

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})

@event.listens_for(engine, "connect")
def activer_cles_etrangeres(connexion, _):
    # Pour appliquer les FOREIGN KEY et les ON DELETE CASCADE que si on le demande a chaque nouvelle connexion
    connexion.execute("PRAGMA foreign_keys = ON")


def get_session():
# Ouvre une session pour une requete, la donne à la route puis la ferme
    with Session(engine) as session:
        yield session