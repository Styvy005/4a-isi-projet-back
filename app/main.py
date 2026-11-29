#  Les routes /api
from fastapi import FastAPI, APIRouter
from .routers import products, menus

app = FastAPI(title="Pol-eat-heck API")

api = APIRouter(prefix="/API")



@app.get("/", summary="Hello world")
def greet():
    return {"message": "Hello World"}

api.include_router(products.router)
api.include_router(menus.router)
app.include_router(api)  