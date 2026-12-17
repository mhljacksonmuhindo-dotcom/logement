from datetime import datetime
from sqlalchemy import (Column, Integer, String, Float, Boolean, ForeignKey,
                        DateTime, UniqueConstraint)
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="student")  # student / landlord / admin
    verified = Column(Boolean, default=False)  # badge "bailleur vérifié"
    created_at = Column(DateTime, default=datetime.utcnow)


class University(Base):
    __tablename__ = "universities"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)


class Listing(Base):
    __tablename__ = "listings"
    id = Column(Integer, primary_key=True)
    landlord_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    price = Column(Float, nullable=False)
    currency = Column(String, default="USD")  # USD / CDF
    kind = Column(String, default="chambre")  # chambre / studio / appartement
    commune = Column(String, index=True)
    landmark = Column(String, default="")  # repère : "derrière l'arrêt X"
    latitude = Column(Float)
    longitude = Column(Float)
    has_water = Column(Boolean, default=False)
    has_electricity = Column(Boolean, default=False)
    status = Column(String, default="pending")  # pending / approved / rejected / rented
    created_at = Column(DateTime, default=datetime.utcnow)

    landlord = relationship("User")
    photos = relationship("Photo", back_populates="listing", cascade="all, delete-orphan")


class Photo(Base):
    __tablename__ = "photos"
    id = Column(Integer, primary_key=True)
    listing_id = Column(Integer, ForeignKey("listings.id"))
    path = Column(String, nullable=False)
    listing = relationship("Listing", back_populates="photos")


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    listing_id = Column(Integer, ForeignKey("listings.id"))


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True)
    listing_id = Column(Integer, ForeignKey("listings.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    reason = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    listing = relationship("Listing")
