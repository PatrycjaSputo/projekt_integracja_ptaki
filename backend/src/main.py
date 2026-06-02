import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
from datetime import timedelta

# Import config FIRST to ensure environment and logging are set up
from src import config
from src.config import logger
from . import models, schemas, crud, auth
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
            # seed initial auth data
            with SessionLocal() as db:
                seed_auth_data(db)

            return
        except Exception as e:
            if attempt == max_retries:
                logger.error(f"CRITICAL: Failed to initialize database after {max_retries} attempts: {e}")
                raise
            logger.warning(f"Database initialization attempt {attempt} failed. Retrying in {retry_delay}s... Error: {e}")
            import time
            time.sleep(retry_delay)

def seed_auth_data(db: Session):
    """
    Seeds the database with default roles and test users if they do not exist.
    """
    # 1. Create Roles
    roles_data = ["user", "admin"]
    for role_name in roles_data:
        role = db.query(models.UserRole).filter(models.UserRole.name == role_name).first()
        if not role:
            new_role = models.UserRole(name=role_name)
            db.add(new_role)
            db.commit()
            logger.info(f"Created default role: {role_name}")

    # 2. Create Test Users
    user_role = db.query(models.UserRole).filter(models.UserRole.name == "user").first()
    admin_role = db.query(models.UserRole).filter(models.UserRole.name == "admin").first()

    test_users = [
        {"username": "testuser", "password": "SuperSecret1", "role_id": user_role.id},
        {"username": "testadmin", "password": "SuperSecret2", "role_id": admin_role.id}
    ]

    for t_user in test_users:
        existing_user = db.query(models.User).filter(models.User.username == t_user["username"]).first()
        if not existing_user:
            hashed_pwd = auth.get_password_hash(t_user["password"])
            new_user = models.User(
                username=t_user["username"],
                hashed_password=hashed_pwd,
                role_id=t_user["role_id"]
            )
            db.add(new_user)
            db.commit()
            logger.info(f"Created test user: {t_user['username']}")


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


# ==========================================
# AUTHENTICATION ENDPOINTS
# ==========================================

@app.post("/api/auth/login", response_model=schemas.Token, tags=["Authentication"])
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Authenticate user and return a JWT token."""
    user = crud.get_user_by_username(db, username=form_data.username)

    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/api/auth/roles", response_model=schemas.UserRoleResponse, tags=["Authentication"])
def create_role(role: schemas.UserRoleCreate, db: Session = Depends(get_db)):
    """Create a new user role (e.g., 'admin', 'researcher')."""
    return crud.create_user_role(db=db, role=role)


@app.get("/api/auth/roles", response_model=List[schemas.UserRoleResponse], tags=["Authentication"])
def get_all_roles(db: Session = Depends(get_db)):
    """Retrieve all available user roles."""
    return crud.get_roles(db)


@app.post("/api/auth/register", response_model=schemas.UserResponse, tags=["Authentication"])
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Passwords will be securely hashed."""
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")

    role_exists = db.query(models.UserRole).filter(models.UserRole.id == user.role_id).first()
    if not role_exists:
        raise HTTPException(status_code=400, detail="Provided role_id does not exist")

    return crud.create_user(db=db, user=user)


# ==========================================
# DATA & ANALYTICS ENDPOINTS (SECURED)
# ==========================================

@app.get("/api/analytics/locations", response_model=List[schemas.LocationResponse], tags=["Analytics"])
def get_available_locations(
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns a list of monitoring locations that have correlated data."""
    locations = crud.get_available_locations(db)
    if not locations:
        raise HTTPException(status_code=404, detail="No locations found.")
    return locations


@app.get("/api/analytics/weekly-trends", response_model=List[schemas.WeeklyTrendResponse], tags=["Analytics"])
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


@app.get("/api/stations", response_model=List[schemas.StationResponse], tags=["Data"])
def get_all_stations(
        skip: int = 0,
        limit: int = 100,
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve the list of monitoring stations."""
    return crud.get_stations(db, skip=skip, limit=limit)


@app.get("/api/birds", response_model=List[schemas.BirdResponse], tags=["Data"])
def get_monitored_species(
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve the list of indicator bird species."""
    return crud.get_birds(db)


@app.get("/api/stations/{station_code}/observations", response_model=List[schemas.ObservationResponse], tags=["Data"])
def get_station_birds(
        station_code: str,
        limit: int = 100,
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Get raw bird sightings that occurred within the radius of a specific station."""
    return crud.get_station_observations(db, station_code=station_code, limit=limit)


@app.get("/api/analytics/{station_code}", tags=["Analytics"])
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


