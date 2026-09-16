"""
Bridge Engineering Recommendation System - Configuration

Loads settings from .env file. All calculations are done locally;
Gemini is used ONLY as an AI reasoning/explanation layer.
"""

from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    # --- Database ---
    DATABASE_URL: str = "postgresql+asyncpg://bridge_user:bridge_pass@localhost:5432/bridge_engineering_db"

    # --- Gemini AI (Reasoning & Explanation Layer ONLY) ---
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # --- Application ---
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    # --- ML Models ---
    MODEL_DIR: str = "app/ml/saved_models"
    TRAINING_DATA_PATH: str = "data/historical_bridges.csv"

    # --- Security ---
    SECRET_KEY: str = "change-this-to-a-random-secret-key"

    @property
    def is_gemini_available(self) -> bool:
        """Check if Gemini API key is configured."""
        return self.GEMINI_API_KEY is not None and self.GEMINI_API_KEY != "your_gemini_api_key_here"

    @property
    def model_dir_path(self) -> Path:
        return Path(self.MODEL_DIR)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
