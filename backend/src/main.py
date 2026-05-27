from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas, crud
from .database import engine, get_db
from .database_views import create_db_views

models.Base.metadata.create_all(bind=engine)

create_db_views(engine)
app = FastAPI(
    title="Eco Birds Analytics API",
    description="Read-Only API serving integrated air pollution and spatial bird occurrence data.",
    version="1.0.0"
)

# === CORS Configuration ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/api/analytics/locations", response_model=List[schemas.LocationResponse])
def get_available_locations(db: Session = Depends(get_db)):
    """Returns a list of all unique monitoring locations that have correlated data."""
    locations = crud.get_available_locations(db)
    if not locations:
         raise HTTPException(status_code=404, detail="No locations found in the analytics view.")
    return locations


@app.get("/api/analytics/weekly-trends", response_model=List[schemas.WeeklyTrendResponse])
def read_weekly_trends(
        station_code: str = Query(None, description="Filter by a specific station code"),
        year_from: int = Query(None, description="Filter from this year (e.g., 2015)"),
        year_to: int = Query(None, description="Filter up to this year (e.g., 2024)"),
        birds: List[str] = Query(None, description="List of exact species names to include"),
        db: Session = Depends(get_db)
):
    """
    Returns the weekly trends showing how bird indicator species correlate
    with the average NO2 exposure levels, factoring in weekly granularity.
    Supports filtering by year range, a list of species names, and station code.
    """
    trends = crud.get_weekly_trends(db, year_from=year_from, year_to=year_to, species_names=birds, station_code=station_code)

    if not trends:
        raise HTTPException(status_code=404, detail="No trends data found for the given criteria.")

    return trends
@app.get("/api/stations/", response_model=List[schemas.StationResponse])
def get_all_stations(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve the list of monitoring stations."""
    return crud.get_stations(db, skip=skip, limit=limit)

@app.get("/api/birds/", response_model=List[schemas.BirdResponse])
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


