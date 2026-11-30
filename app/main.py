# Point de depart du back : on cree l'application et on y branche toutes les routes /api
from fastapi import FastAPI, APIRouter
from .routers import products, menus, auth, closures, users, orders

# L'application elle-meme : c'est elle qu'uvicorn lance
app = FastAPI(title="Pol-eat-heck API")

# Un "routeur" qui regroupe toutes les routes de l'API sous l'adresse /api
# (comme ecrit dans le README : http://localhost:8000/api)
api = APIRouter(prefix="/api")


@app.get("/", summary="Hello world")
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
