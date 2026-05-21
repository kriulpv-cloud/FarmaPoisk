import json
import os
import re
import datetime
from collections import defaultdict
from typing import List, Optional

import requests
from fastapi import APIRouter, Depends, HTTPException, Request, Query, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session

from crud import get_all_drugs, get_all_substances
from database import SessionLocal
from models import Drug, Substance, Disease, PharmacyPartner, PartnerDataset, City, Pharmacy

router = APIRouter()
templates = Jinja2Templates(directory="templates")

SEARCHBASES_DIR = "searchbases"
os.makedirs(SEARCHBASES_DIR, exist_ok=True)


# ─── Dependency ───────────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── Pydantic schemas ─────────────────────────────────────────────────────────

class DrugCreate(BaseModel):
    name: str
    used_forms: Optional[str] = None
    image_url: Optional[str] = None
    atc_code: Optional[str] = None
    description: Optional[str] = None


class DrugUpdate(BaseModel):
    name: Optional[str] = None
    used_forms: Optional[str] = None
    image_url: Optional[str] = None
    atc_code: Optional[str] = None
    description: Optional[str] = None


class DrugOut(BaseModel):
    id: int
    name: str
    used_forms: Optional[str]
    image_url: Optional[str]
    atc_code: Optional[str]
    description: Optional[str]
    model_config = {"from_attributes": True}


class SubstanceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    synonyms: Optional[str] = ""
    common_drugs: Optional[str] = ""


class SubstanceRead(SubstanceCreate):
    id: int
    model_config = {"from_attributes": True}


class DiseaseCreate(BaseModel):
    name: str
    description: Optional[str] = None
    symptoms: Optional[str] = None
    common_drugs: Optional[str] = None
    synonyms: Optional[str] = None


class DiseaseRead(DiseaseCreate):
    id: int
    model_config = {"from_attributes": True}


class PartnerCreate(BaseModel):
    name: str
    website_url: Optional[str] = None
    data_url: Optional[str] = None
    description: Optional[str] = None
    is_active: bool = True


class PartnerOut(PartnerCreate):
    id: int
    model_config = {"from_attributes": True}


# ─── Admin JSON API (Swagger) ─────────────────────────────────────────────────

@router.get("/drugs/", response_model=List[DrugOut], tags=["api: drugs"])
def get_drugs(db: Session = Depends(get_db)):
    return db.query(Drug).all()


@router.post("/drugs/", response_model=DrugOut, tags=["api: drugs"])
def create_drug(drug: DrugCreate, db: Session = Depends(get_db)):
    db_drug = Drug(**drug.model_dump())
    db.add(db_drug)
    db.commit()
    db.refresh(db_drug)
    return db_drug


@router.put("/drugs/{drug_id}", response_model=DrugOut, tags=["api: drugs"])
def update_drug(drug_id: int, drug_update: DrugUpdate, db: Session = Depends(get_db)):
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Drug not found")
    for key, value in drug_update.model_dump(exclude_unset=True).items():
        setattr(drug, key, value)
    db.commit()
    db.refresh(drug)
    return drug


@router.delete("/drugs/{drug_id}", tags=["api: drugs"])
def delete_drug(drug_id: int, db: Session = Depends(get_db)):
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Drug not found")
    db.delete(drug)
    db.commit()
    return {"detail": "Drug deleted"}


@router.get("/substances/", response_model=List[SubstanceRead], tags=["api: substances"])
def get_substances(db: Session = Depends(get_db)):
    return db.query(Substance).all()


@router.get("/substances/{substance_id}", response_model=SubstanceRead, tags=["api: substances"])
def get_substance(substance_id: int, db: Session = Depends(get_db)):
    s = db.query(Substance).filter(Substance.id == substance_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Substance not found")
    return s


@router.post("/substances/", response_model=SubstanceRead, tags=["api: substances"])
def create_substance(substance: SubstanceCreate, db: Session = Depends(get_db)):
    obj = Substance(**substance.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/substances/{substance_id}", tags=["api: substances"])
def delete_substance(substance_id: int, db: Session = Depends(get_db)):
    s = db.query(Substance).filter(Substance.id == substance_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Substance not found")
    db.delete(s)
    db.commit()
    return {"detail": f"Substance {substance_id} deleted"}


@router.get("/diseases/", response_model=List[DiseaseRead], tags=["api: diseases"])
def get_diseases(db: Session = Depends(get_db)):
    return db.query(Disease).all()


@router.get("/diseases/{disease_id}", response_model=DiseaseRead, tags=["api: diseases"])
def get_disease(disease_id: int, db: Session = Depends(get_db)):
    d = db.query(Disease).filter(Disease.id == disease_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Disease not found")
    return d


@router.post("/diseases/", response_model=DiseaseRead, tags=["api: diseases"])
def create_disease(disease: DiseaseCreate, db: Session = Depends(get_db)):
    obj = Disease(**disease.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/diseases/{disease_id}", tags=["api: diseases"])
def delete_disease(disease_id: int, db: Session = Depends(get_db)):
    d = db.query(Disease).filter(Disease.id == disease_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Disease not found")
    db.delete(d)
    db.commit()
    return {"ok": True}


@router.get("/partners/", response_model=List[PartnerOut], tags=["api: partners"])
def get_partners(db: Session = Depends(get_db)):
    return db.query(PharmacyPartner).all()


@router.post("/partners/", response_model=PartnerOut, tags=["api: partners"])
def create_partner(partner: PartnerCreate, db: Session = Depends(get_db)):
    obj = PharmacyPartner(**partner.model_dump(), created_at=datetime.datetime.now())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/partners/{partner_id}", tags=["api: partners"])
def delete_partner(partner_id: int, db: Session = Depends(get_db)):
    p = db.query(PharmacyPartner).filter(PharmacyPartner.id == partner_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Partner not found")
    db.delete(p)
    db.commit()
    return {"detail": "Partner deleted"}


@router.post("/partners/{partner_id}/update_data", tags=["api: partners"])
def update_partner_data(partner_id: int, db: Session = Depends(get_db)):
    partner = db.query(PharmacyPartner).filter(PharmacyPartner.id == partner_id).first()
    if not partner:
        raise HTTPException(status_code=404, detail="Partner not found")
    if not partner.data_url:
        raise HTTPException(status_code=400, detail="data_url не задан")
    url = partner.data_url
    if not url.startswith("http"):
        url = "http://" + url
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Ошибка загрузки: {e}")
    filename = f"partner_{partner_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(SEARCHBASES_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(resp.text)
    db.query(PartnerDataset).filter(
        PartnerDataset.partner_id == partner_id,
        PartnerDataset.is_current == True,
    ).update({"is_current": False})
    db.add(PartnerDataset(
        partner_id=partner_id, filename=filename, file_format="json",
        downloaded_at=datetime.datetime.now(), is_current=True,
    ))
    db.commit()
    return {"detail": f"Данные обновлены, файл: {filename}"}


# ─── HTML Admin panel ─────────────────────────────────────────────────────────

def _admin_context(db: Session):
    return {
        "drugs":      db.query(Drug).order_by(Drug.name).all(),
        "diseases":   db.query(Disease).order_by(Disease.name).all(),
        "cities":     db.query(City).order_by(City.name).all(),
        "pharmacies": db.query(Pharmacy).all(),
        "partners":   db.query(PharmacyPartner).order_by(PharmacyPartner.name).all(),
    }


@router.get("/admin", response_class=HTMLResponse, tags=["admin panel"])
def admin_panel(request: Request, db: Session = Depends(get_db), msg: str = ""):
    ctx = _admin_context(db)
    ctx["msg"] = msg
    return templates.TemplateResponse(request, "admin.html", ctx)


@router.post("/admin/drugs/add", response_class=RedirectResponse, tags=["admin panel"])
def admin_add_drug(
    db: Session = Depends(get_db),
    name: str = Form(...),
    used_forms: str = Form(""),
    atc_code: str = Form(""),
    description: str = Form(""),
):
    db.add(Drug(
        name=name.strip(),
        used_forms=used_forms.strip() or None,
        atc_code=atc_code.strip() or None,
        description=description.strip() or None,
    ))
    db.commit()
    return RedirectResponse("/admin?msg=Препарат+добавлен", status_code=303)


@router.post("/admin/drugs/delete/{drug_id}", response_class=RedirectResponse, tags=["admin panel"])
def admin_delete_drug(drug_id: int, db: Session = Depends(get_db)):
    d = db.query(Drug).filter(Drug.id == drug_id).first()
    if d:
        db.delete(d)
        db.commit()
    return RedirectResponse("/admin?msg=Препарат+удалён", status_code=303)


@router.post("/admin/diseases/add", response_class=RedirectResponse, tags=["admin panel"])
def admin_add_disease(
    db: Session = Depends(get_db),
    name: str = Form(...),
    synonyms: str = Form(""),
    description: str = Form(""),
    symptoms: str = Form(""),
    common_drugs: str = Form(""),
):
    db.add(Disease(
        name=name.strip(),
        synonyms=synonyms.strip() or None,
        description=description.strip() or None,
        symptoms=symptoms.strip() or None,
        common_drugs=common_drugs.strip() or None,
    ))
    db.commit()
    return RedirectResponse("/admin?msg=Заболевание+добавлено", status_code=303)


@router.post("/admin/diseases/delete/{disease_id}", response_class=RedirectResponse, tags=["admin panel"])
def admin_delete_disease(disease_id: int, db: Session = Depends(get_db)):
    d = db.query(Disease).filter(Disease.id == disease_id).first()
    if d:
        db.delete(d)
        db.commit()
    return RedirectResponse("/admin?msg=Заболевание+удалено", status_code=303)


@router.post("/admin/cities/add", response_class=RedirectResponse, tags=["admin panel"])
def admin_add_city(db: Session = Depends(get_db), name: str = Form(...)):
    existing = db.query(City).filter(City.name.ilike(name.strip())).first()
    if not existing:
        db.add(City(name=name.strip()))
        db.commit()
    return RedirectResponse("/admin?msg=Город+добавлен", status_code=303)


@router.post("/admin/cities/delete/{city_id}", response_class=RedirectResponse, tags=["admin panel"])
def admin_delete_city(city_id: int, db: Session = Depends(get_db)):
    c = db.query(City).filter(City.id == city_id).first()
    if c:
        db.delete(c)
        db.commit()
    return RedirectResponse("/admin?msg=Город+удалён", status_code=303)


@router.post("/admin/pharmacies/add", response_class=RedirectResponse, tags=["admin panel"])
def admin_add_pharmacy(
    db: Session = Depends(get_db),
    name: str = Form(...),
    city_id: int = Form(...),
    address: str = Form(""),
    phone: str = Form(""),
    working_hours: str = Form(""),
):
    db.add(Pharmacy(
        name=name.strip(),
        city_id=city_id,
        address=address.strip() or None,
        phone=phone.strip() or None,
        working_hours=working_hours.strip() or None,
    ))
    db.commit()
    return RedirectResponse("/admin?msg=Аптека+добавлена", status_code=303)


@router.post("/admin/pharmacies/delete/{pharmacy_id}", response_class=RedirectResponse, tags=["admin panel"])
def admin_delete_pharmacy(pharmacy_id: int, db: Session = Depends(get_db)):
    p = db.query(Pharmacy).filter(Pharmacy.id == pharmacy_id).first()
    if p:
        db.delete(p)
        db.commit()
    return RedirectResponse("/admin?msg=Аптека+удалена", status_code=303)


@router.post("/admin/partners/add", response_class=RedirectResponse, tags=["admin panel"])
def admin_add_partner(
    db: Session = Depends(get_db),
    name: str = Form(...),
    website_url: str = Form(""),
    data_url: str = Form(""),
    description: str = Form(""),
):
    db.add(PharmacyPartner(
        name=name.strip(),
        website_url=website_url.strip() or None,
        data_url=data_url.strip() or None,
        description=description.strip() or None,
        is_active=True,
        created_at=datetime.datetime.now(),
    ))
    db.commit()
    return RedirectResponse("/admin?msg=Партнёр+добавлен", status_code=303)


@router.post("/admin/partners/delete/{partner_id}", response_class=RedirectResponse, tags=["admin panel"])
def admin_delete_partner_form(partner_id: int, db: Session = Depends(get_db)):
    p = db.query(PharmacyPartner).filter(PharmacyPartner.id == partner_id).first()
    if p:
        db.delete(p)
        db.commit()
    return RedirectResponse("/admin?msg=Партнёр+удалён", status_code=303)


@router.post("/admin/partners/refresh/{partner_id}", response_class=RedirectResponse, tags=["admin panel"])
def admin_refresh_partner(partner_id: int, db: Session = Depends(get_db)):
    partner = db.query(PharmacyPartner).filter(PharmacyPartner.id == partner_id).first()
    if not partner or not partner.data_url:
        return RedirectResponse("/admin?msg=Ошибка:+нет+data_url", status_code=303)
    url = partner.data_url
    if not url.startswith("http"):
        url = "http://" + url
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        return RedirectResponse(f"/admin?msg=Ошибка+загрузки", status_code=303)
    filename = f"partner_{partner_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(SEARCHBASES_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(resp.text)
    db.query(PartnerDataset).filter(
        PartnerDataset.partner_id == partner_id,
        PartnerDataset.is_current == True,
    ).update({"is_current": False})
    db.add(PartnerDataset(
        partner_id=partner_id, filename=filename, file_format="json",
        downloaded_at=datetime.datetime.now(), is_current=True,
    ))
    db.commit()
    return RedirectResponse("/admin?msg=Данные+партнёра+обновлены", status_code=303)


# ─── User pages ───────────────────────────────────────────────────────────────

@router.get("/search", response_class=HTMLResponse, tags=["user"])
def search(
    request: Request,
    query: str = Query(""),
    city: str = Query(""),
    db: Session = Depends(get_db),
):
    results = []
    cities = set()

    active_partners = db.query(PharmacyPartner).filter(PharmacyPartner.is_active == True).all()

    for partner in active_partners:
        dataset = (
            db.query(PartnerDataset)
            .filter(PartnerDataset.partner_id == partner.id, PartnerDataset.is_current == True)
            .first()
        )
        if not dataset:
            continue
        filepath = os.path.join(SEARCHBASES_DIR, dataset.filename)
        if not os.path.exists(filepath):
            continue
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue

        for item in data:
            in_stock = item.get("in_stock", [])
            for stock_entry in in_stock:
                pharmacy = stock_entry.get("pharmacy", {})
                address = pharmacy.get("address", "")
                city_match = re.search(r"г\.\s*([\w\s-]+?)(?:,|$)", address)
                item_city = city_match.group(1).strip() if city_match else ""
                if item_city:
                    cities.add(item_city)

            name_match = not query or query.lower() in item.get("name", "").lower()
            composition_match = not query or query.lower() in (item.get("composition") or "").lower()
            if not (name_match or composition_match):
                continue

            for stock_entry in in_stock:
                pharmacy = stock_entry.get("pharmacy", {})
                address = pharmacy.get("address", "")
                city_match = re.search(r"г\.\s*([\w\s-]+?)(?:,|$)", address)
                item_city = city_match.group(1).strip() if city_match else ""

                if city and city.lower() not in item_city.lower():
                    continue

                base_url = partner.website_url or ""
                if base_url and not base_url.startswith("http"):
                    base_url = "http://" + base_url
                item_url = item.get("url", "")
                full_url = base_url.rstrip("/") + item_url if item_url else base_url

                results.append({
                    "name": item.get("name", ""),
                    "form": item.get("form", ""),
                    "dosage": item.get("dosage", ""),
                    "composition": item.get("composition", ""),
                    "short_description": item.get("short_description", ""),
                    "price": stock_entry.get("price", ""),
                    "quantity": stock_entry.get("quantity", 0),
                    "pharmacy": {
                        "name": pharmacy.get("name", ""),
                        "address": address,
                        "phone": pharmacy.get("phone", ""),
                        "working_hours": pharmacy.get("working_hours", ""),
                    },
                    "source_url": full_url,
                    "partner_name": partner.name,
                })

    sorted_cities = sorted(cities)

    return templates.TemplateResponse(
        request, "search_results.html",
        {"results": results, "query": query, "city": city,
         "cities": sorted_cities, "total": len(results)},
    )


@router.get("/reference/drugs", response_class=HTMLResponse, tags=["user"])
def reference_drugs(request: Request):
    drugs = get_all_drugs()
    grouped = defaultdict(list)
    for drug in sorted(drugs, key=lambda d: d.name.lower()):
        grouped[drug.name[0].upper()].append(drug)
    return templates.TemplateResponse(
        request, "reference_drugs.html",
        {"grouped_drugs": dict(sorted(grouped.items()))},
    )


@router.get("/reference/drugs/{drug_id}", response_class=HTMLResponse, tags=["user"])
def drug_detail(drug_id: int, request: Request):
    db = SessionLocal()
    try:
        drug = db.query(Drug).filter(Drug.id == drug_id).first()
        if not drug:
            return templates.TemplateResponse(request, "404.html", {}, status_code=404)
    finally:
        db.close()
    return templates.TemplateResponse(request, "drug_detail.html", {"drug": drug})


@router.get("/reference/substances", response_class=HTMLResponse, tags=["user"])
def list_substances(request: Request):
    substances = get_all_substances()
    return templates.TemplateResponse(request, "substances_list.html", {"substances": substances})


@router.get("/reference/substances/{substance_id}", response_class=HTMLResponse, tags=["user"])
def substance_detail(request: Request, substance_id: int):
    db = SessionLocal()
    try:
        substance = db.query(Substance).filter(Substance.id == substance_id).first()
        if not substance:
            return templates.TemplateResponse(request, "404.html", {}, status_code=404)
        drug_names = [n.strip() for n in (substance.common_drugs or "").split(",") if n.strip()]
        linked_drugs = {name: db.query(Drug).filter(Drug.name == name).first()
                        for name in drug_names}
    finally:
        db.close()
    return templates.TemplateResponse(
        request, "substance_detail.html",
        {"substance": substance, "linked_drugs": linked_drugs},
    )


@router.get("/reference/diseases", response_class=HTMLResponse, tags=["user"])
def list_diseases(request: Request):
    db = SessionLocal()
    try:
        diseases = db.query(Disease).order_by(Disease.name).all()
    finally:
        db.close()
    return templates.TemplateResponse(request, "diseases_list.html", {"diseases": diseases})


@router.get("/reference/diseases/{disease_id}", response_class=HTMLResponse, tags=["user"])
def disease_detail(request: Request, disease_id: int):
    db = SessionLocal()
    try:
        disease = db.query(Disease).filter(Disease.id == disease_id).first()
        if not disease:
            return templates.TemplateResponse(request, "404.html", {}, status_code=404)
        linked_drugs = {}
        if disease.common_drugs:
            for name in [n.strip() for n in disease.common_drugs.split(",") if n.strip()]:
                linked_drugs[name] = db.query(Drug).filter(Drug.name.ilike(name)).first()
    finally:
        db.close()
    return templates.TemplateResponse(
        request, "disease_detail.html",
        {"disease": disease, "linked_drugs": linked_drugs},
    )
