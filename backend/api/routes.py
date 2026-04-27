"""
FastAPI route handlers.
This module handles HTTP concerns ONLY: request validation, DB persistence,
response formatting. All agent logic lives in agent/orchestrator.py.
"""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agent import orchestrator, tools
from db.database import get_db
from db.models import CostBreakdown, Itinerary, Trip

logger = logging.getLogger(__name__)
router = APIRouter()


# --------------------------------------------------------------------------- #
# Pydantic request / response schemas
# --------------------------------------------------------------------------- #
class PlanTripRequest(BaseModel):
    prompt: str

    class Config:
        json_schema_extra = {
            "example": {"prompt": "Plan a 2-day trip to Munnar under ₹5000"}
        }


class TripSummary(BaseModel):
    id: int
    destination: str
    days: int
    budget: float
    total_cost: Optional[float]
    raw_prompt: str
    created_at: str


# --------------------------------------------------------------------------- #
# POST /plan-trip — main agent endpoint
# --------------------------------------------------------------------------- #
@router.post("/plan-trip", summary="Run the AI travel planning agent")
async def plan_trip(request: PlanTripRequest, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """
    Entry point for the AI agent. Accepts a natural language prompt and returns
    a complete structured travel plan.

    The agent orchestrator handles:
      1. NLU (intent extraction)
      2. Tool planning
      3. Tool execution (places, transport, stays, itinerary, cost)
      4. Result synthesis

    The plan is also persisted to the SQLite database.
    """
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    # ── Run the agent ─────────────────────────────────────────────────────── #
    plan = await orchestrator.plan_trip(request.prompt)

    if plan.get("error"):
        raise HTTPException(status_code=422, detail=plan["error"])

    # ── Persist to SQLite ─────────────────────────────────────────────────── #
    try:
        cost = plan.get("cost_breakdown", {})
        trip = Trip(
            raw_prompt=request.prompt,
            destination=plan["destination"],
            days=plan["days"],
            budget=plan["budget"],
            total_cost=cost.get("total"),
        )
        db.add(trip)
        await db.flush()  # get trip.id before adding children

        # Persist itinerary
        for day_plan in plan.get("itinerary", []):
            db.add(Itinerary(
                trip_id=trip.id,
                day=day_plan["day"],
                morning=day_plan.get("morning"),
                afternoon=day_plan.get("afternoon"),
                evening=day_plan.get("evening"),
            ))

        # Persist cost breakdown
        cost_categories = {
            "transport": cost.get("transport", 0),
            "stay": cost.get("stay", 0),
            "food": cost.get("food", 0),
            "activities": cost.get("activities", 0),
        }
        for category, amount in cost_categories.items():
            db.add(CostBreakdown(trip_id=trip.id, category=category, amount=amount))

        await db.commit()
        plan["trip_id"] = trip.id
    except Exception as exc:
        logger.error("Failed to save trip to DB: %s", exc, exc_info=True)
        await db.rollback()
        # Don't fail the whole request if DB save fails
        plan["trip_id"] = None
        plan["db_warning"] = "Trip could not be saved to database."

    return plan


# --------------------------------------------------------------------------- #
# GET /places — direct tool call
# --------------------------------------------------------------------------- #
@router.get("/places", summary="Search tourist places for a destination")
async def get_places(destination: str) -> Dict[str, Any]:
    """
    Directly call the search_places tool for a given destination.
    Uses OpenTripMap → Overpass → static data (in priority order).
    """
    if not destination.strip():
        raise HTTPException(status_code=400, detail="destination query param is required.")
    places = await tools.search_places(destination)
    return {"destination": destination, "count": len(places), "places": places}


# --------------------------------------------------------------------------- #
# GET /transport — direct tool call
# --------------------------------------------------------------------------- #
@router.get("/transport", summary="Get transport options between two cities")
async def get_transport(source: str, destination: str) -> Dict[str, Any]:
    """
    Directly call the get_transport_options tool.
    Returns heuristic transport options based on haversine distance.
    """
    if not destination.strip():
        raise HTTPException(status_code=400, detail="destination query param is required.")
    source = source.strip() or "Unknown"
    options = await tools.get_transport_options(source, destination)
    return {"source": source, "destination": destination, "options": options}


# --------------------------------------------------------------------------- #
# GET /stays — direct tool call
# --------------------------------------------------------------------------- #
@router.get("/stays", summary="Get budget stay options for a destination")
async def get_stays(destination: str, budget: float = 5000.0) -> Dict[str, Any]:
    """
    Directly call the get_budget_stays tool.
    Returns accommodation options within the given budget.
    """
    if not destination.strip():
        raise HTTPException(status_code=400, detail="destination query param is required.")
    stays = await tools.get_budget_stays(destination, budget)
    return {"destination": destination, "budget": budget, "count": len(stays), "stays": stays}


# --------------------------------------------------------------------------- #
# GET /trips — list all saved trips
# --------------------------------------------------------------------------- #
@router.get("/trips", summary="List all previously saved travel plans")
async def list_trips(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Return all trips saved in the SQLite database."""
    result = await db.execute(select(Trip).order_by(Trip.created_at.desc()))
    trips = result.scalars().all()
    return {
        "count": len(trips),
        "trips": [
            {
                "id": t.id,
                "destination": t.destination,
                "days": t.days,
                "budget": t.budget,
                "total_cost": t.total_cost,
                "raw_prompt": t.raw_prompt,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in trips
        ],
    }


# --------------------------------------------------------------------------- #
# GET /trips/{trip_id} — detailed trip with itinerary
# --------------------------------------------------------------------------- #
@router.get("/trips/{trip_id}", summary="Get a saved travel plan with full itinerary")
async def get_trip(trip_id: int, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Return a single saved trip with its full itinerary and cost breakdown."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found.")

    itin_result = await db.execute(
        select(Itinerary).where(Itinerary.trip_id == trip_id).order_by(Itinerary.day)
    )
    cost_result = await db.execute(
        select(CostBreakdown).where(CostBreakdown.trip_id == trip_id)
    )

    return {
        "id": trip.id,
        "destination": trip.destination,
        "days": trip.days,
        "budget": trip.budget,
        "total_cost": trip.total_cost,
        "raw_prompt": trip.raw_prompt,
        "created_at": trip.created_at.isoformat() if trip.created_at else None,
        "itinerary": [
            {"day": i.day, "morning": i.morning, "afternoon": i.afternoon, "evening": i.evening}
            for i in itin_result.scalars().all()
        ],
        "cost_breakdown": {
            c.category: c.amount for c in cost_result.scalars().all()
        },
    }
