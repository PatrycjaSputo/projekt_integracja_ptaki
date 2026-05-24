from sqlalchemy.orm import Session
from . import models, schemas

# ==========================================
# STATION OPERATIONS
# ==========================================

def get_stations(db: Session, skip: int = 0, limit: int = 100):
    """Retrieve a list of stations with pagination."""
    return db.query(models.Station).offset(skip).limit(limit).all()

def get_station_by_code(db: Session, station_code: str):
    """Find a specific station by its unique code."""
    return db.query(models.Station).filter(models.Station.station_code == station_code).first()

def create_station(db: Session, station: schemas.StationCreate):
    """Create and save a new monitoring station."""
    db_station = models.Station(
        station_code=station.station_code,
        city=station.city,
        latitude=station.latitude,
        longitude=station.longitude
    )
    db.add(db_station)
    db.commit()
    db.refresh(db_station)
    return db_station


# ==========================================
# POLLUTION LEVEL OPERATIONS
# ==========================================

def create_pollution_level(db: Session, pollution: schemas.PollutionLevelCreate):
    """Log a new air pollution measurement."""
    db_pollution = models.PollutionLevel(
        parameter=pollution.parameter,
        value=pollution.value,
        timestamp=pollution.timestamp,
        station_code=pollution.station_code
    )
    db.add(db_pollution)
    db.commit()
    db.refresh(db_pollution)
    return db_pollution


# ==========================================
# BIRD OPERATIONS
# ==========================================

def get_birds(db: Session, skip: int = 0, limit: int = 100):
    """Retrieve a list of bird species."""
    return db.query(models.Bird).offset(skip).limit(limit).all()

def get_bird_by_id(db: Session, bird_id: int):
    """Find a bird species by its ID (GBIF TaxonKey)."""
    return db.query(models.Bird).filter(models.Bird.id == bird_id).first()

def create_bird(db: Session, bird: schemas.BirdCreate):
    """Add a new bird species to the database."""
    db_bird = models.Bird(
        id=bird.id,
        species_name=bird.species_name
    )
    db.add(db_bird)
    db.commit()
    db.refresh(db_bird)
    return db_bird


# ==========================================
# OBSERVATION OPERATIONS
# ==========================================

def create_observation(db: Session, observation: schemas.ObservationCreate):
    """Record a new bird observation occurrence."""
    db_observation = models.Observation(
        timestamp=observation.timestamp,
        search_radius=observation.search_radius,
        latitude=observation.latitude,
        longitude=observation.longitude,
        bird_id=observation.bird_id,
        station_code=observation.station_code
    )
    db.add(db_observation)
    db.commit()
    db.refresh(db_observation)
    return db_observation

def get_observations_by_station(db: Session, station_code: str):
    """Retrieve all bird observations recorded near a specific station."""
    return db.query(models.Observation).filter(models.Observation.station_code == station_code).all()


# ==========================================
# RAW BIRD OCCURRENCE OPERATIONS (GBIF)
# ==========================================

def create_bird_occurrence(db: Session, occurrence: schemas.BirdOccurrenceCreate):
    """Log a raw bird occurrence from GBIF data."""
    db_occurrence = models.BirdOccurrence(
        gbif_id=occurrence.gbif_id,
        bird_id=occurrence.bird_id,
        latitude=occurrence.latitude,
        longitude=occurrence.longitude,
        observation_date=occurrence.observation_date
    )
    db.add(db_occurrence)
    db.commit()
    db.refresh(db_occurrence)
    return db_occurrence

def get_bird_occurrences(db: Session, skip: int = 0, limit: int = 100):
    """Retrieve raw bird occurrences with pagination."""
    return db.query(models.BirdOccurrence).offset(skip).limit(limit).all()