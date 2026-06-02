from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import schemas, crud, auth, models
from ..database import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/locations", response_model=List[schemas.LocationResponse])
def get_available_locations(
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns a list of monitoring locations that have correlated data."""
    locations = crud.get_available_locations(db)
    if not locations:
        raise HTTPException(status_code=404, detail="No locations found.")
    return locations

@router.get("/weekly-trends", response_model=List[schemas.WeeklyTrendResponse])
def read_weekly_trends(
        station_code: str = Query(None, description="Filter by station code"),
        year_from: int = Query(None, description="Filter from year"),
        year_to: int = Query(None, description="Filter to year"),
        birds: List[str] = Query(None, description="List of species names"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns the weekly trends showing how bird indicator species correlate with NO2 exposure."""
    trends = crud.get_weekly_trends(db, year_from=year_from, year_to=year_to, species_names=birds,
                                    station_code=station_code)
    if not trends:
        raise HTTPException(status_code=404, detail="No trends data found.")
    return trends

@router.get("/{station_code}")
def get_integrated_analytics(
        station_code: str,
        parameter: str = "NO2",
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns high-level statistics for a station."""
    result = crud.get_station_analytics(db, station_code=station_code, param=parameter)
    if result["pollution_records"] == 0:
        raise HTTPException(status_code=404, detail="No data found for this station")
    return result