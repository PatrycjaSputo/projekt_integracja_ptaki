from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

# Import local modules using relative imports
from . import models, schemas, crud, database
from .database import engine, get_db

# Create all database tables based on our models
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Eco Birds API",
    description="API for analyzing the impact of air pollution on urban bird occurrences in Poland.",
    version="1.0.0"
)


# ==========================================
# STATION ENDPOINTS
# ==========================================

@app.get("/api/stations/", response_model=List[schemas.StationResponse])
def read_stations(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve all air monitoring stations."""
    return crud.get_stations(db, skip=skip, limit=limit)


@app.post("/api/stations/", response_model=schemas.StationResponse, status_code=201)
def create_station(station: schemas.StationCreate, db: Session = Depends(get_db)):
    """Add a new monitoring station to the system."""
    db_station = crud.get_station_by_code(db, station_code=station.station_code)
    if db_station:
        raise HTTPException(status_code=400, detail="Station code already registered")
    return crud.create_station(db=db, station=station)


# ==========================================
# POLLUTION LEVEL ENDPOINTS
# ==========================================

@app.post("/api/pollution/", response_model=schemas.PollutionLevelResponse, status_code=201)
def create_pollution_record(pollution: schemas.PollutionLevelCreate, db: Session = Depends(get_db)):
    """Record a new pollution measurement (NO2/NOx)."""
    # Check if station exists before adding data
    db_station = crud.get_station_by_code(db, station_code=pollution.station_code)
    if not db_station:
        raise HTTPException(status_code=404, detail="Station not found")
    return crud.create_pollution_level(db=db, pollution=pollution)


# ==========================================
# BIRD ENDPOINTS
# ==========================================

@app.get("/api/birds/", response_model=List[schemas.BirdResponse])
def read_birds(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve the list of monitored bird species."""
    return crud.get_birds(db, skip=skip, limit=limit)


@app.post("/api/birds/", response_model=schemas.BirdResponse, status_code=201)
def create_bird_species(bird: schemas.BirdCreate, db: Session = Depends(get_db)):
    """Add a new bird species (GBIF Taxon) to the database."""
    db_bird = crud.get_bird_by_id(db, bird_id=bird.id)
    if db_bird:
        raise HTTPException(status_code=400, detail="Bird species already exists")
    return crud.create_bird(db=db, bird=bird)


# ==========================================
# OBSERVATION ENDPOINTS
# ==========================================

@app.post("/api/observations/", response_model=schemas.ObservationResponse, status_code=201)
def create_bird_observation(observation: schemas.ObservationCreate, db: Session = Depends(get_db)):
    """Log a specific bird sighting near a station."""
    # Validate that both station and bird exist
    if not crud.get_station_by_code(db, observation.station_code):
        raise HTTPException(status_code=404, detail="Station not found")
    if not crud.get_bird_by_id(db, observation.bird_id):
        raise HTTPException(status_code=404, detail="Bird species not found")

    return crud.create_observation(db=db, observation=observation)


@app.get("/api/stations/{station_code}/observations", response_model=List[schemas.ObservationResponse])
def read_observations_by_station(station_code: str, db: Session = Depends(get_db)):
    """Get all bird observations recorded for a specific station."""
    db_station = crud.get_station_by_code(db, station_code=station_code)
    if not db_station:
        raise HTTPException(status_code=404, detail="Station not found")
    return crud.get_observations_by_station(db, station_code=station_code)


# ==========================================
# RAW BIRD OCCURRENCE ENDPOINTS (GBIF CSV)
# ==========================================

@app.post("/api/bird-occurrences/", response_model=schemas.BirdOccurrenceResponse, status_code=201)
def create_raw_bird_occurrence(occurrence: schemas.BirdOccurrenceCreate, db: Session = Depends(get_db)):
    """Insert a raw bird occurrence parsed directly from the GBIF CSV file."""
    # Ensure bird species exists before logging an occurrence
    if not crud.get_bird_by_id(db, bird_id=occurrence.bird_id):
        raise HTTPException(status_code=404, detail="Bird species not found in database. Add bird species first.")

    # Normally you'd also check if gbif_id is already in the DB, to prevent duplicate records

    return crud.create_bird_occurrence(db=db, occurrence=occurrence)


@app.get("/api/bird-occurrences/", response_model=List[schemas.BirdOccurrenceResponse])
def read_bird_occurrences(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve raw bird occurrences from GBIF."""
    return crud.get_bird_occurrences(db, skip=skip, limit=limit)