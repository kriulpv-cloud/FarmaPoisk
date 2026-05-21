import re
from typing import List, Optional

from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session

import crud
from database import SessionLocal
from models import Medicine, Pharmacy, Stock

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── Pydantic schemas ─────────────────────────────────────────────────────────

class PharmacyInfoSchema(BaseModel):
    id: int
    name: str
    address: str
    phone: Optional[str]
    email: Optional[str]
    working_hours: Optional[str]
    model_config = {"from_attributes": True}


class StockInfoSchema(BaseModel):
    pharmacy: PharmacyInfoSchema
    price: float
    quantity: int
    model_config = {"from_attributes": True}


class MedicineWithStockSchema(BaseModel):
    id: int
    article: str
    name: str
    short_description: str
    full_description: str
    form: str
    dosage: str
    manufacturer: Optional[str]
    barcode: Optional[str]
    storage_conditions: Optional[str]
    composition: Optional[str]
    contraindications: Optional[str]
    side_effects: Optional[str]
    url: str
    main_image_url: Optional[str]
    in_stock: List[StockInfoSchema]
    model_config = {"from_attributes": True}


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    medicines = crud.get_all_medicines(db)
    return templates.TemplateResponse(request, "index.html", {"medicines": medicines})


@router.get("/medicine/{article}", response_class=HTMLResponse)
def medicine_card(article: str, request: Request, db: Session = Depends(get_db)):
    medicine = db.query(Medicine).filter(Medicine.article == article).first()
    if not medicine:
        raise HTTPException(status_code=404, detail="Лекарство не найдено")
    return templates.TemplateResponse(request, "medicine_card.html", {"medicine": medicine})


@router.get("/medicines", response_class=HTMLResponse, tags=["medicines"])
def get_medicines(request: Request, db: Session = Depends(get_db)):
    medicines = db.query(Medicine).all()
    return templates.TemplateResponse(request, "medicines_list.html", {"medicines": medicines})


@router.get("/pharmacies", tags=["pharmacies"])
def get_pharmacies(db: Session = Depends(get_db)):
    return db.query(Pharmacy).all()


@router.get("/stock", tags=["stock"])
def get_stock(db: Session = Depends(get_db)):
    return db.query(Stock).all()


def _build_stock_map(db: Session) -> list:
    stocks = crud.get_full_stock_info(db)
    medicine_map: dict = {}
    for stock in stocks:
        med = stock.medicine
        mid = med.id
        if mid not in medicine_map:
            medicine_map[mid] = {
                "id": med.id,
                "article": med.article,
                "name": med.name,
                "short_description": med.short_description,
                "full_description": med.full_description,
                "form": med.form,
                "dosage": med.dosage,
                "manufacturer": med.manufacturer,
                "barcode": med.barcode,
                "storage_conditions": med.storage_conditions,
                "composition": med.composition,
                "contraindications": med.contraindications,
                "side_effects": med.side_effects,
                "url": f"/medicine/{med.article}",
                "main_image_url": med.main_image_url or "",
                "in_stock": [],
            }
        medicine_map[mid]["in_stock"].append({
            "pharmacy": {
                "id": stock.pharmacy.id,
                "name": stock.pharmacy.name,
                "address": stock.pharmacy.address,
                "phone": stock.pharmacy.phone,
                "email": stock.pharmacy.email,
                "working_hours": stock.pharmacy.working_hours,
            },
            "price": float(stock.price),
            "quantity": stock.quantity,
        })
    return list(medicine_map.values())


@router.get("/full_stock_json", response_model=List[MedicineWithStockSchema], tags=["stock"])
def get_full_stock_json(db: Session = Depends(get_db)):
    return _build_stock_map(db)


def _safe_filename(filename: str) -> str:
    filename = filename.strip().split("/")[-1].split("\\")[-1]
    filename = re.sub(r"[^a-zA-Z0-9_.-]", "_", filename)
    if not filename.endswith(".json"):
        filename += ".json"
    return filename


@router.get("/full_stock_json_load", tags=["stock"])
def download_full_stock_json(
    db: Session = Depends(get_db),
    filename: str = "full_stock.json",
):
    safe_name = _safe_filename(filename)
    data = _build_stock_map(db)
    return JSONResponse(
        content=data,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
