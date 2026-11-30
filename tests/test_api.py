# Tests de bout en bout : chaque test part d'une base neuve (schema + triggers + seed du depot db)
# Lancer avec : pytest   (depuis la racine du depot)

import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlmodel import Session, create_engine

from app.database import get_session
from app.main import app
from app.security import hasher

DB_DIR = Path(__file__).resolve().parent.parent / "db"
DEMAIN = (date.today() + timedelta(days=1)).isoformat()


@pytest.fixture
def client(tmp_path):
    # tmp_path : un dossier temporaire donne par pytest, efface apres le test (la vraie base n'est jamais touchee)
    chemin = tmp_path / "test.db"
    with sqlite3.connect(chemin) as c:
        for nom in ("schema.sql", "triggers.sql", "seed.sql"):
            c.executescript((DB_DIR / nom).read_text(encoding="utf-8"))
        # Un administrateur connu pour les tests
        c.execute("INSERT INTO USERS (username, password_hash, role) VALUES ('chef', ?, 'ADMIN')",
                  (hasher("motdepasse-admin"),))
    engine = create_engine(f"sqlite:///{chemin}", connect_args={"check_same_thread": False})
    event.listen(engine, "connect", lambda con, _: con.execute("PRAGMA foreign_keys = ON"))

    def session_de_test():
        with Session(engine) as s:
            yield s

    # dependency_overrides : pendant le test, toutes les routes recoivent une session sur la base de test
    app.dependency_overrides[get_session] = session_de_test
    yield TestClient(app)   # TestClient : envoie des requetes a l'app sans lancer de vrai serveur
    app.dependency_overrides.clear()


def connecter(client, nom, mdp):
    # Se connecte et renvoie l'en-tete a mettre dans les requetes suivantes
    r = client.post("/api/auth/login", data={"username": nom, "password": mdp})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def inscrire(client, nom="daniel"):
    # Cree un compte, puis se connecte avec le mot de passe genere
    r = client.post("/api/auth/register", json={"username": nom})
    assert r.status_code == 201, r.text
    return connecter(client, nom, r.json()["generated_password"]), r.json()


def test_public_sans_connexion(client):
    assert client.get("/api/").json() == {"message": "Hello World"}
    assert len(client.get("/api/products").json()) > 0
    assert len(client.get("/api/menus/1").json()["products"]) > 0
    assert client.get("/api/menus/999").status_code == 404
    assert client.get("/api/closures").status_code == 200


def test_compte_et_mot_de_passe(client):
    entetes, compte = inscrire(client)
    assert len(compte["generated_password"]) == 12 and compte["role"] == "USER"
    assert client.post("/api/auth/register", json={"username": "daniel"}).status_code == 409
    assert client.get("/api/auth/me", headers=entetes).json()["username"] == "daniel"
    assert client.get("/api/auth/me").status_code == 401
    r = client.patch("/api/auth/me/password", headers=entetes,
                     json={"old_password": compte["generated_password"], "new_password": "nouveau-mdp"})
    assert r.status_code == 204
    connecter(client, "daniel", "nouveau-mdp")
    assert client.post("/api/auth/login", data={"username": "daniel", "password": "x"}).status_code == 401


def test_commande_stock_et_annulation(client):
    entetes, _ = inscrire(client)
    stock = client.get("/api/products/1").json()["stock"]
    r = client.post("/api/orders", headers=entetes,
                    json={"pickup_date": DEMAIN, "items": [{"product_id": 1, "quantity": 2}]})
    assert r.status_code == 201, r.text
    assert client.get("/api/products/1").json()["stock"] == stock - 2   # le trigger a retire 2
    client.patch(f"/api/orders/{r.json()['id']}/cancel", headers=entetes)
    assert client.get("/api/products/1").json()["stock"] == stock       # le trigger a rendu le stock


def test_triggers_refusent(client):
    entetes, _ = inscrire(client)
    r = client.post("/api/orders", headers=entetes,
                    json={"pickup_date": DEMAIN, "items": [{"product_id": 2, "quantity": 999}]})
    assert r.status_code == 409 and "stock" in r.json()["detail"]
    admin = connecter(client, "chef", "motdepasse-admin")
    client.post("/api/closures", headers=admin, json={"closure_date": DEMAIN})
    r = client.post("/api/orders", headers=entetes,
                    json={"pickup_date": DEMAIN, "items": [{"product_id": 1, "quantity": 1}]})
    assert r.status_code == 409 and "fermé" in r.json()["detail"]


def test_admin(client):
    user, compte = inscrire(client)
    admin = connecter(client, "chef", "motdepasse-admin")
    assert client.post("/api/products", headers=user, json={"name": "Soupe", "price": 3}).status_code == 403
    r = client.post("/api/products", headers=admin, json={"name": "Soupe", "price": 3, "stock": 10})
    assert r.status_code == 201
    assert client.patch(f"/api/products/{r.json()['id']}", headers=admin, json={"stock": 0}).json()["stock"] == 0
    m = client.post("/api/menus", headers=admin, json={"name": "Semaine", "availability_type": "WEEK",
                    "start_date": "2026-12-01", "end_date": "2026-12-05", "products": [{"product_id": 3}]})
    assert m.status_code == 201
    assert client.post("/api/closures", headers=admin, json={"closure_date": "2026-12-24"}).status_code == 201
    assert client.post("/api/closures", headers=admin, json={"closure_date": "2026-12-24"}).status_code == 409
    # Un compte bloque ne peut plus rien faire
    assert client.patch(f"/api/users/{compte['id']}/block", headers=admin, json={"is_blocked": True}).status_code == 200
    assert client.get("/api/auth/me", headers=user).status_code == 403
