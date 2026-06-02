import os
import yaml
import logging
import sys
from pathlib import Path
from dotenv import load_dotenv

# Base Directory: backend/src/
BASE_DIR = Path(__file__).resolve().parent

# Project Root: backend/
PROJECT_ROOT = BASE_DIR.parent

# Load .env variables
load_dotenv()

# --- Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("birds_api")

# Load YAML configuration
CONFIG_PATH = PROJECT_ROOT / "config.yaml"
with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    _config = yaml.safe_load(f)

DATABASE_URL = os.getenv("DATABASE_URL")

# Exported Configuration & Paths
DATA_PATHS = _config["data_paths"]
PROCESSING_SETTINGS = _config["processing_settings"]

# Resolve absolute paths for data (relative to src/)
POLLUTION_DIR = BASE_DIR / DATA_PATHS["pollution_dir"]
STATIONS_JSON = BASE_DIR / DATA_PATHS["stations_json"]
BIRDS_CSV = BASE_DIR / DATA_PATHS["birds_csv"]
SPECIES_MAPPING_JSON = BASE_DIR / DATA_PATHS["species_mapping_json"]

# Search Radius & Chunk Size
SEARCH_RADIUS_KM = float(PROCESSING_SETTINGS["search_radius_km"])
CHUNK_SIZE_CSV = int(PROCESSING_SETTINGS["chunk_size_csv"])

# JWT authentication configuration

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

_expire_minutes = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES")

if not JWT_SECRET_KEY:
    raise RuntimeError("CRITICAL ERROR: 'JWT_SECRET_KEY' is missing in the environment or .env file!")

if not _expire_minutes:
    raise RuntimeError("CRITICAL ERROR: 'ACCESS_TOKEN_EXPIRE_MINUTES' is missing in the environment or .env file!")

ACCESS_TOKEN_EXPIRE_MINUTES = int(_expire_minutes)

