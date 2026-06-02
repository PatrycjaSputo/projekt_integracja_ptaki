from sqlalchemy.orm import Session
from src import crud, config
from src.config import logger

# === Global Caches ===
# Stores pre-calculated filter options (cities, years, species) to avoid heavy DB queries on every request.
_analytics_options_cache = None

def update_options_cache(db: Session):
    """
    Triggers a fresh calculation of analytics options and updates the global cache.
    """
    global _analytics_options_cache
    logger.info("Updating analytics options cache...")
    try:
        _analytics_options_cache = crud.get_analytics_options(db)
        logger.info("Analytics options cache updated successfully.")
    except Exception as e:
        logger.error(f"Failed to update analytics options cache: {e}")

def get_cached_options(db: Session):
    """
    Returns the cached options or updates the cache if it's missing.
    """
    global _analytics_options_cache
    if _analytics_options_cache is None:
        update_options_cache(db)
    return _analytics_options_cache
