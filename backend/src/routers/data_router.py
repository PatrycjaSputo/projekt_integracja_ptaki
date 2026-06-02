from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src import schemas, crud, auth, models
from src.database import get_db

router = APIRouter(prefix="/api", tags=["Data"])

@router.get("/stations", response_model=List[schemas.StationResponse])
def get_all_stations(
        skip: int = 0,
        limit: int = 100,
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve the list of monitoring stations."""
    return crud.get_stations(db, skip=skip, limit=limit)

@router.get("/birds", response_model=List[schemas.BirdResponse])
def get_monitored_species(
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve the list of indicator bird species."""
    return crud.get_birds(db)

@router.get("/stations/{station_code}/observations", response_model=List[schemas.ObservationResponse])
def get_station_birds(
        station_code: str,
        limit: int = 100,
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Get raw bird sightings that occurred within the radius of a specific station."""
    return crud.get_station_observations(db, station_code=station_code, limit=limit)