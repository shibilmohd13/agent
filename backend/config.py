"""
Central configuration for the AI Travel Planner backend.
API keys are loaded from a .env file in the backend directory.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # OpenTripMap free API key — sign up at https://opentripmap.io/product
    # If not provided, the app falls back to Nominatim + static data only.
    OPENTRIPMAP_API_KEY: str = ""

    # SQLite database path (relative to backend/)
    DATABASE_URL: str = "sqlite+aiosqlite:///./travel_planner.db"

    # CORS origin for the React dev server
    CORS_ORIGIN: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
