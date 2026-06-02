import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import initialization scripts
from .initialization import init_db, run_auto_import
from .routers import auth_router, analytics_router, data_router



# Changed parameter name to 'fastapi_app' to avoid shadowing global 'app' variable
@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    init_db()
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



# === Include Routers ===
app.include_router(auth_router.router)
app.include_router(analytics_router.router)
app.include_router(data_router.router)