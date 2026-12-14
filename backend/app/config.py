import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Base directories
BACKEND_DIR = Path(__file__).resolve().parent.parent
BASE_DATA_DIR = BACKEND_DIR / "data"

class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Lung Mapping System"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api"
    
    # Storage Paths
    DATA_DIR: Path = BASE_DATA_DIR
    UPLOAD_DIR: Path = BASE_DATA_DIR / "uploads"
    PROCESSED_DIR: Path = BASE_DATA_DIR / "processed"
    MODELS_DIR: Path = BASE_DATA_DIR / "models"
    REPORTS_DIR: Path = BASE_DATA_DIR / "reports"
    
    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DATA_DIR}/smart_lung.db"
    
    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",
    ]
    
    # Audio Specifications
    TARGET_SAMPLING_RATE: int = 16000
    MIN_AUDIO_DURATION_SEC: float = 2.0
    MAX_AUDIO_DURATION_SEC: float = 120.0
    MAX_UPLOAD_SIZE_BYTES: int = 25 * 1024 * 1024  # 25 MB
    
    # Bandpass filter range (Hz) for respiratory sounds
    # Normal sounds, crackles, wheezes reside primarily between 80 Hz and 2000 Hz
    FILTER_LOWCUT: float = 80.0
    FILTER_HIGHCUT: float = 2000.0
    FILTER_ORDER: int = 4
    
    # Standard Anatomical Recording Locations
    STANDARD_LOCATIONS: list[dict] = [
        {"id": "left_upper_anterior", "name": "Left Upper Anterior (LUA)", "side": "left", "view": "anterior", "zone": "upper"},
        {"id": "right_upper_anterior", "name": "Right Upper Anterior (RUA)", "side": "right", "view": "anterior", "zone": "upper"},
        {"id": "left_lower_anterior", "name": "Left Lower Anterior (LLA)", "side": "left", "view": "anterior", "zone": "lower"},
        {"id": "right_lower_anterior", "name": "Right Lower Anterior (RLA)", "side": "right", "view": "anterior", "zone": "lower"},
        {"id": "left_upper_posterior", "name": "Left Upper Posterior (LUP)", "side": "left", "view": "posterior", "zone": "upper"},
        {"id": "right_upper_posterior", "name": "Right Upper Posterior (RUP)", "side": "right", "view": "posterior", "zone": "upper"},
        {"id": "left_lower_posterior", "name": "Left Lower Posterior (LLP)", "side": "left", "view": "posterior", "zone": "lower"},
        {"id": "right_lower_posterior", "name": "Right Lower Posterior (RLP)", "side": "right", "view": "posterior", "zone": "lower"},
    ]
    
    # Model Metadata
    ACTIVE_MODEL_FILENAME: str = "lung_sound_classifier.joblib"
    ACTIVE_SCALER_FILENAME: str = "feature_scaler.joblib"
    ACTIVE_CONFIG_FILENAME: str = "model_config.json"

    class Config:
        case_sensitive = True

settings = Settings()

# Ensure critical directories exist
for directory in [settings.DATA_DIR, settings.UPLOAD_DIR, settings.PROCESSED_DIR, settings.MODELS_DIR, settings.REPORTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

