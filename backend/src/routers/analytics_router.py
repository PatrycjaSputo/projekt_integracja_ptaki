from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src import schemas, crud, auth, models, cache
from src.database import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/options", response_model=schemas.AnalyticsOptionsResponse)
def read_analytics_options(db: Session = Depends(get_db)):
    """
    Returns the list of available cities, years, and species names
    to populate filters in the frontend dashboard.
    Uses a pre-calculated global cache for instant response times.
    """
    return cache.get_cached_options(db)


@router.get("/cities", response_model=List[str])
def get_top_cities_list(
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns the top 10 largest cities in Poland that exist in the database."""
    return crud.get_top_cities(db)


@router.get("/weekly-report", response_model=schemas.MapDataResponse)
def get_weekly_station_report(
        year: int = Query(..., description="The year to retrieve data for"),
        week: int = Query(..., description="The week number (1-53)"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns detailed bird observations and NO2 data for all stations for a specific week."""
    report = crud.get_weekly_station_report(db, year=year, week=week)
    return report


@router.get("/weekly-trends", response_model=List[schemas.WeeklyTrendResponse])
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
