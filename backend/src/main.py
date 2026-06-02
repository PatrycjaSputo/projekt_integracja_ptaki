import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

# Import config FIRST to ensure environment and logging are set up
from src import config
from src.config import logger
from . import models, auth
from .database import engine, SessionLocal
from .database_views import create_db_views
from .scripts.data_integration.data_importer import DatabaseImporter
from .routers import auth_router, analytics_router, data_router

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
    """Seeds the database with default roles and test users if they do not exist."""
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
    """Granularly checks each stage of the data pipeline and imports only what is missing."""
    logger.info("Starting background auto-import process...")
    try:
        with SessionLocal() as db:
            needs_stations = db.query(models.Station).count() == 0
            needs_pollution = db.query(models.PollutionLevel).count() == 0
            needs_birds = db.query(models.BirdOccurrence).count() == 0
            needs_observations = db.query(models.Observation).count() == 0

        importer = DatabaseImporter(engine.url)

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

# === Include Routers ===
app.include_router(auth_router.router)
app.include_router(analytics_router.router)
app.include_router(data_router.router)