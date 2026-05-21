import random

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from crud import get_all_drugs, init_db
from database import create_tables, SessionLocal, engine, Base
from routes import router
import models  # noqa: F401 — ensure models are registered

app = FastAPI(
    title="Информационно-справочная система поиска лекарств",
    description="Поиск лекарственных препаратов в аптеках",
    version="1.0.0",
)

templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    init_db()


app.include_router(router)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
def read_index(request: Request):
    drugs = get_all_drugs()
    random.shuffle(drugs)
    sample = drugs[:8]
    return templates.TemplateResponse(request, "index.html", {"drugs": sample})
