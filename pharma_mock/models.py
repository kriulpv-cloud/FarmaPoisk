from sqlalchemy import Column, Integer, String, Text, Date, Numeric, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True)
    article = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    short_description = Column(String(512), nullable=False)
    full_description = Column(Text, nullable=False)
    form = Column(String(100), nullable=False)
    dosage = Column(String(100), nullable=False)
    manufacturer = Column(String(255), nullable=True)
    barcode = Column(String(100), nullable=True)
    expiration_date = Column(Date, nullable=True)
    storage_conditions = Column(String(255), nullable=True)
    composition = Column(Text, nullable=True)
    contraindications = Column(Text, nullable=True)
    side_effects = Column(Text, nullable=True)
    main_image_url = Column(String(512), nullable=True)

    stocks = relationship("Stock", back_populates="medicine")
    images = relationship("MedicineImage", back_populates="medicine", cascade="all, delete-orphan")


class Pharmacy(Base):
    __tablename__ = "pharmacies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    address = Column(String(512), nullable=False)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    working_hours = Column(String(255), nullable=True)

    stocks = relationship("Stock", back_populates="pharmacy")


class Stock(Base):
    __tablename__ = "stock"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(Integer, ForeignKey("medicines.id"), nullable=False)
    pharmacy_id = Column(Integer, ForeignKey("pharmacies.id"), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    quantity = Column(Integer, nullable=False)

    medicine = relationship("Medicine", back_populates="stocks")
    pharmacy = relationship("Pharmacy", back_populates="stocks")


class MedicineImage(Base):
    __tablename__ = "medicine_images"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(Integer, ForeignKey("medicines.id"), nullable=False)
    image_url = Column(String(512), nullable=False)
    description = Column(String(255), nullable=True)

    medicine = relationship("Medicine", back_populates="images")
