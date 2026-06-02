from sqlalchemy.orm import Session
from sqlalchemy import func, text
import bcrypt
from . import models, schemas

# ==========================================
# AUTHENTICATION OPERATIONS
# ==========================================

def get_password_hash(password: str) -> str:
    """Hashes a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed_password.decode('utf-8')


def create_user_role(db: Session, role: schemas.UserRoleCreate):
    """Creates a new user role (e.g., admin)."""
    db_role = models.UserRole(name=role.name)
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role


def get_roles(db: Session):
    """Retrieves all available user roles."""
    return db.query(models.UserRole).all()


def get_user_by_username(db: Session, username: str):
    """Finds a user by their unique username."""
    return db.query(models.User).filter(models.User.username == username).first()


def create_user(db: Session, user: schemas.UserCreate):
    """Registers a new user, saving their password as a secure hash."""
    hashed_pwd = get_password_hash(user.password)

    db_user = models.User(
        username=user.username,
        hashed_password=hashed_pwd,
        role_id=user.role_id
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# ==========================================
# ANALYTICS & READ OPERATIONS
# ==========================================

def get_stations(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Station).offset(skip).limit(limit).all()

def get_birds(db: Session):
    return db.query(models.Bird).all()

def get_station_observations(db: Session, station_code: str, limit: int = 100):
    """Retrieves all matched bird observations for a specific station."""
    return db.query(models.Observation).filter(models.Observation.station_code == station_code).limit(limit).all()

def get_station_analytics(db: Session, station_code: str, param: str = "NO2"):
    """
    Returns an aggregated overview of pollution for a station, along with the total
    number of birds observed in its vicinity.
    """
    # 1. Get pollution averages
    pollution_stats = db.query(
        func.avg(models.PollutionLevel.value).label("average_value"),
        func.count(models.PollutionLevel.id).label("total_measurements")
    ).filter(
        models.PollutionLevel.station_code == station_code,
        models.PollutionLevel.parameter == param
    ).first()

    # 2. Get total birds count from the Spatial Join table
    bird_count = db.query(func.count(models.Observation.id)).filter(
        models.Observation.station_code == station_code
    ).scalar()

    return {
        "station_code": station_code,
        "parameter": param,
        "average_value": round(float(pollution_stats.average_value), 2) if pollution_stats.average_value else 0.0,
        "pollution_records": pollution_stats.total_measurements or 0,
        "birds_nearby": bird_count or 0
    }



def get_available_locations(db: Session):
    """
    Returns a list of unique monitoring locations extracted from the view.
    """
    # noinspection SqlResolve
    query = text("""
                 SELECT DISTINCT station_code, city
                 FROM v_weekly_bird_pollution_trends
                 ORDER BY city, station_code
                 """)
    result = db.execute(query).fetchall()

    locations = []
    for row in result:
        locations.append({
            "station_code": row[0],
            "city": row[1]
        })
    return locations


def get_weekly_trends(db: Session, year_from: int = None, year_to: int = None, species_names: list[str] = None,
                      station_code: str = None):
    """
    Retrieves the aggregated weekly trends of bird sightings and their
    associated NO2 exposure levels directly from the PostgreSQL View.
    Allows dynamic filtering by year range, species, and specific station.
    """
    base_query = """
                 SELECT species_name, \
                        station_code, \
                        city, \
                        year::int, \
                        week_number::int,
                        season, \
                        sightings_count::int, \
                        avg_no2_exposure::float
                 FROM v_weekly_bird_pollution_trends
                 WHERE 1 = 1 \
                 """
    params = {}

    if year_from is not None:
        base_query += " AND year >= :year_from"
        params["year_from"] = year_from

    if year_to is not None:
        base_query += " AND year <= :year_to"
        params["year_to"] = year_to

    if species_names:
        base_query += " AND species_name = ANY(CAST(:species_names AS text[]))"
        params["species_names"] = species_names
    if station_code:
        base_query += " AND station_code = :station_code"
        params["station_code"] = station_code

    base_query += " ORDER BY year DESC, week_number DESC"

    # noinspection SqlResolve
    query = text(base_query)
    result = db.execute(query, params).fetchall()

    trends = []
    for row in result:
        trends.append({
            "species_name": row.species_name,
            "station_code": row.station_code,
            "city": row.city,
            "year": row.year,
            "week_number": row.week_number,
            "season": row.season,
            "sightings_count": row.sightings_count,
            "avg_no2_exposure": row.avg_no2_exposure
        })

    return trends