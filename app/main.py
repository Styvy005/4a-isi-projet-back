# Point de depart du back : on cree l'application et on y branche toutes les routes /api
from pathlib import Path

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routers import products, menus, auth, closures, users, orders

# L'application elle-meme : c'est elle qu'uvicorn lance
app = FastAPI(title="Pol-eat-heck API")

# CORS : le navigateur bloque une page du port 5500 (le front) qui appelle le port 8000 (le back),
# sauf si le back dit "j'accepte les appels venant de ces adresses"
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],  # d'ou viennent les appels acceptes
    allow_methods=["*"],                                              # GET, POST, PATCH, DELETE...
    allow_headers=["*"],                                              # dont l'en-tete Authorization (le jeton)
)

# Un "routeur" qui regroupe toutes les routes de l'API sous l'adresse /api
# (comme ecrit dans le README : http://localhost:8000/api)
api = APIRouter(prefix="/api")


# GET /api/ : pour verifier rapidement que l'API repond
# (la page d'accueil "/" est maintenant le site du front, voir en bas)
@api.get("/", summary="Hello world")
def greet():
    return {"message": "Hello World"}

# On branche chaque groupe de routes dans /api
api.include_router(products.router)   # /api/products
api.include_router(menus.router)      # /api/menus
api.include_router(auth.router)       # /api/auth
api.include_router(closures.router)   # /api/closures
api.include_router(users.router)      # /api/users
api.include_router(orders.router)     # /api/orders
app.include_router(api)

# Le depot front (sous-module dans le dossier front/) est servi tel quel sur http://localhost:8000/
# Comme le site et l'API ont alors la meme adresse, le navigateur n'a meme plus besoin de CORS
# Place en dernier : les routes /api au-dessus restent prioritaires
FRONT = Path(__file__).resolve().parent.parent / "front"
if (FRONT / "index.html").exists():
    app.mount("/", StaticFiles(directory=FRONT, html=True), name="front")
