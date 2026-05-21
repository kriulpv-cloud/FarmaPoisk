from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship
from database import Base


class Drug(Base):
    __tablename__ = "drugs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    used_forms = Column(Text)
    image_url = Column(String, nullable=True)
    atc_code = Column(String, nullable=True)
    description = Column(Text)


class Substance(Base):
    __tablename__ = "substances"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    synonyms = Column(Text)
    common_drugs = Column(Text)


class Disease(Base):
    __tablename__ = "diseases"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    symptoms = Column(Text)
    common_drugs = Column(Text)
    synonyms = Column(Text)


class City(Base):
    __tablename__ = "cities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    pharmacies = relationship("Pharmacy", back_populates="city")


class Pharmacy(Base):
    __tablename__ = "pharmacies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    address = Column(String)
    phone = Column(String, nullable=True)
    working_hours = Column(String, nullable=True)
    city_id = Column(Integer, ForeignKey("cities.id"), nullable=True)
    city = relationship("City", back_populates="pharmacies")


class PharmacyPartner(Base):
    __tablename__ = "pharmacy_partners"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    website_url = Column(String)
    data_url = Column(String)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP)


class PartnerDataset(Base):
    __tablename__ = "partner_datasets"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(Integer, ForeignKey("pharmacy_partners.id"))
    filename = Column(String)
    file_format = Column(String)
    downloaded_at = Column(TIMESTAMP)
    is_current = Column(Boolean, default=False)
    partner = relationship("PharmacyPartner", backref="datasets")
