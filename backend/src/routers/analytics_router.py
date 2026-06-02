from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import schemas, crud, auth, models
from ..database import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@app.get("/options", response_model=schemas.AnalyticsOptionsResponse)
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


@app.get("/weekly-trends", response_model=List[schemas.WeeklyTrendResponse])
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
