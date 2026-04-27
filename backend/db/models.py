"""
SQLAlchemy models for the Travel Planner database.
Three tables: trips (parent), itinerary (child), cost_breakdown (child).
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Trip(Base):
    """Top-level saved travel plan."""
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_prompt = Column(Text, nullable=False)
    destination = Column(String(200), nullable=False)
    days = Column(Integer, nullable=False)
    budget = Column(Float, nullable=False)
    total_cost = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    itinerary = relationship("Itinerary", back_populates="trip", cascade="all, delete-orphan")
    cost_breakdown = relationship("CostBreakdown", back_populates="trip", cascade="all, delete-orphan")


class Itinerary(Base):
    """Per-day schedule belonging to a trip."""
    __tablename__ = "itinerary"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    day = Column(Integer, nullable=False)
    morning = Column(Text, nullable=True)
    afternoon = Column(Text, nullable=True)
    evening = Column(Text, nullable=True)

    trip = relationship("Trip", back_populates="itinerary")


class CostBreakdown(Base):
    """Per-category cost record belonging to a trip."""
    __tablename__ = "cost_breakdown"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    category = Column(String(100), nullable=False)
    amount = Column(Float, nullable=False)

    trip = relationship("Trip", back_populates="cost_breakdown")
