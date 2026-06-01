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
load_dotenv(PROJECT_ROOT / ".env")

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

# Search Radius & Chunk Size
SEARCH_RADIUS_KM = float(PROCESSING_SETTINGS["search_radius_km"])
CHUNK_SIZE_CSV = int(PROCESSING_SETTINGS["chunk_size_csv"])
