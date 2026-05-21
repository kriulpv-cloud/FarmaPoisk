from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from crud import init_db
from database import create_tables
from routes import router
import models  # noqa: F401

app = FastAPI(
    title="PharmaMia — Имитационная сеть аптек",
    description="Вспомогательная система для тестирования основной ИСС",
    version="1.0.0",
)


@app.on_event("startup")
def startup_event():
    create_tables()
    init_db()


app.include_router(router)

import os
os.makedirs("static/images", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
