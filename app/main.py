#  Les routes /api
from fastapi import FastAPI, APIRouter
from .routers import products

app = FastAPI(title="Pol-eat-heck API")

api = APIRouter(prefix="/API")



@app.get("/", summary="Hello world")
def greet():
    return {"message": "Hello World"}

api.include_router(products.router)
app.include_router(api)  