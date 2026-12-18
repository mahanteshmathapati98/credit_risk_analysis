import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings:
    PROJECT_NAME: str = "Credit Risk Classification Platform"
    PROJECT_DESCRIPTION: str = "Academic Machine Learning Platform for Credit Risk Assessment"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    
    # Storage paths
    BASE_DIR: Path = BASE_DIR
    DATASETS_DIR: Path = BASE_DIR / "datasets"
    SAVED_MODELS_DIR: Path = BASE_DIR / "saved_models"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'credit_risk.db'}"
    
    # Upload constraints
    MAX_UPLOAD_SIZE_MB: int = 25
    ALLOWED_EXTENSIONS: list[str] = [".csv"]
    
    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

settings = Settings()

# Ensure directories exist
settings.DATASETS_DIR.mkdir(parents=True, exist_ok=True)
settings.SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
