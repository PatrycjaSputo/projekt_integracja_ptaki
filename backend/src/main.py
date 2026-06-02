import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

# Import config FIRST to ensure environment and logging are set up
from src import config
from src.config import logger
from . import models, schemas, crud
from .database import engine, get_db, SessionLocal
from .database_views import create_db_views
from .scripts.data_integration.data_importer import DatabaseImporter

# Ensure tables and views exist on startup
def init_db():
    logger.info("Initializing database schema...")
    max_retries = 5
    retry_delay = 2
    for attempt in range(1, max_retries + 1):
        try:
            models.Base.metadata.create_all(bind=engine)
            create_db_views(engine)
            logger.info("Database schema and views initialized successfully.")
            return
        except Exception as e:
            if attempt == max_retries:
                logger.error(f"CRITICAL: Failed to initialize database after {max_retries} attempts: {e}")
                raise
            logger.warning(f"Database initialization attempt {attempt} failed. Retrying in {retry_delay}s... Error: {e}")
            import time
            time.sleep(retry_delay)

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


def run_auto_import():
    """
    Granularly checks each stage of the data pipeline and
    imports only what is missing.
    """
    logger.info("Starting background auto-import process...")
    try:
        # Use a temporary session to check status, then close it immediately
        # to avoid holding locks during heavy import operations.
        with SessionLocal() as db:
            needs_stations = db.query(models.Station).count() == 0
            needs_pollution = db.query(models.PollutionLevel).count() == 0
            needs_birds = db.query(models.BirdOccurrence).count() == 0
            needs_observations = db.query(models.Observation).count() == 0

        importer = DatabaseImporter(engine)

        # Stage 1: Stations
        if needs_stations:
            logger.info("Auto-Import: Stations table empty. Importing...")
            importer.import_stations(config.STATIONS_JSON)
        else:
            logger.info("Auto-Import: Stations already present.")

        # Stage 2: Pollution Data
        if needs_pollution:
            logger.info("Auto-Import: Pollution data empty. Importing...")
            importer.import_pollution(config.POLLUTION_DIR)
        else:
            logger.info("Auto-Import: Pollution data already present.")

        # Stage 3: Bird Occurrences
        if needs_birds:
            logger.info("Auto-Import: Bird occurrences empty. Importing...")
            importer.import_raw_birds_from_csv(config.BIRDS_CSV, config.CHUNK_SIZE_CSV)
        else:
            logger.info("Auto-Import: Bird occurrences already present.")

        # Stage 4: Spatial Join (Observations)
        if needs_observations:
            logger.info("Auto-Import: Integrated observations empty. Running spatial join...")
            importer.generate_observations_via_spatial_join(config.SEARCH_RADIUS_KM)
        else:
            logger.info("Auto-Import: Observations already present.")

        # After all imports are done, pre-calculate the analytics options cache
        with SessionLocal() as db:
            update_options_cache(db)

        logger.info("Auto-Import: All stages verified.")
    except Exception as e:
        logger.error(f"Auto-Import: Error during background initialization: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize schema synchronously before starting the app
    init_db()
    # Start the auto-import in a background thread
    asyncio.create_task(asyncio.to_thread(run_auto_import))
    yield

app = FastAPI(
    title="Eco Birds Analytics API",
    description="Integrated air pollution and bird occurrence data analysis.",
    version="1.0.0",
    lifespan=lifespan
)

# === CORS Configuration ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/analytics/options", response_model=schemas.AnalyticsOptionsResponse)
def read_analytics_options(db: Session = Depends(get_db)):
    """
    Returns the list of available cities, years, and species names 
    to populate filters in the frontend dashboard.
    Uses a pre-calculated global cache for instant response times.
    """
    global _analytics_options_cache
    if _analytics_options_cache is None:
        # Fallback if cache isn't ready yet, though it should be populated during lifespan
        update_options_cache(db)
    
    return _analytics_options_cache


@app.get("/api/analytics/weekly-trends", response_model=List[schemas.WeeklyTrendResponse])
def read_weekly_trends(
        city: str = Query(..., description="Filter by city name"),
        year: int = Query(..., description="Filter by specific year"),
        birds: List[str] = Query(..., description="List of species names"),
        db: Session = Depends(get_db)
):
    """
    Returns the weekly trends showing how bird indicator species correlate
    with the average NO2 exposure levels for a specific city and year.
    Ensures data for all 52 weeks is returned, even if sightings are zero.
    """
    trends = crud.get_weekly_trends(db, year=year, species_names=birds, city=city)

    if not trends:
        raise HTTPException(status_code=404, detail="No trends data found for the selected criteria.")
    return trends

@app.get("/api/stations", response_model=List[schemas.StationResponse])
def get_all_stations(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve the list of monitoring stations."""
    return crud.get_stations(db, skip=skip, limit=limit)

@app.get("/api/birds", response_model=List[schemas.BirdResponse])
def get_monitored_species(db: Session = Depends(get_db)):
    """Retrieve the list of indicator bird species."""
    return crud.get_birds(db)

@app.get("/api/stations/{station_code}/observations", response_model=List[schemas.ObservationResponse])
def get_station_birds(station_code: str, limit: int = 100, db: Session = Depends(get_db)):
    """Get raw bird sightings that occurred within the radius of a specific station."""
    return crud.get_station_observations(db, station_code=station_code, limit=limit)

@app.get("/api/analytics/{station_code}")
def get_integrated_analytics(station_code: str, parameter: str = "NO2", db: Session = Depends(get_db)):
    """
    Returns high-level statistics for a station, combining average pollution levels
    with the volume of bird sightings.
    """
    result = crud.get_station_analytics(db, station_code=station_code, param=parameter)
    if result["pollution_records"] == 0:
        raise HTTPException(status_code=404, detail="No data found for this station")
    return result


