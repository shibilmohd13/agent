"""
FastAPI application entry point for the AI Travel Planner backend.
"""
import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db.database import init_db
from api.routes import router

# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #
app = FastAPI(
    title="🌍 AI Travel Planner Agent",
    description=(
        "A rule-based AI agent that understands natural language travel requests, "
        "dynamically selects tools, calls free public APIs, and returns a structured trip plan."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# --------------------------------------------------------------------------- #
# CORS — allow React dev server
# --------------------------------------------------------------------------- #
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.CORS_ORIGIN, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #
app.include_router(router, tags=["Travel Planner"])


# --------------------------------------------------------------------------- #
# Startup / Shutdown lifecycle
# --------------------------------------------------------------------------- #
@app.on_event("startup")
async def startup_event():
    logger.info("Starting AI Travel Planner backend…")
    await init_db()
    logger.info("SQLite database initialised.")
    if not settings.OPENTRIPMAP_API_KEY:
        logger.warning(
            "OPENTRIPMAP_API_KEY not set. Using Overpass + static data as fallbacks. "
            "Get a free key at https://opentripmap.io/product and add it to backend/.env"
        )


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down AI Travel Planner backend.")


# --------------------------------------------------------------------------- #
# Health check
# --------------------------------------------------------------------------- #
@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "AI Travel Planner Agent",
        "status": "running",
        "docs": "/docs",
        "opentripmap_configured": bool(settings.OPENTRIPMAP_API_KEY),
    }
