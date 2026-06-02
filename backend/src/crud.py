from sqlalchemy.orm import Session
from sqlalchemy import func, text
import bcrypt
from . import models, schemas, auth

# ==========================================
# AUTHENTICATION OPERATIONS
# ==========================================

def create_user_role(db: Session, role: schemas.UserRoleCreate):
    db_role = models.UserRole(name=role.name)
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role


def get_roles(db: Session):
    return db.query(models.UserRole).all()


def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def create_user(db: Session, user: schemas.UserCreate):
    hashed_pwd = auth.get_password_hash(user.password)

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

def get_analytics_options(db: Session):
    """
    Returns lists of available cities, years, and species names for filtering.
    Filters cities to only include the top 10 by observation count.
    """
    # Query only top 10 cities with the most observations
    top_cities_query = text("""
        SELECT s.city 
        FROM stations s 
        JOIN observations o ON s.station_code = o.station_code 
        GROUP BY s.city 
        ORDER BY COUNT(o.id) DESC 
        LIMIT 10
    """)
    cities = db.execute(top_cities_query).fetchall()

    species = db.query(models.Bird.species_name).distinct().order_by(models.Bird.species_name).all()
    species_list = ["wszystkie"] + [s[0] for s in species]

    # Get distinct years from pollution_levels, limited to the last 10 years
    years_query = text("""
        SELECT DISTINCT EXTRACT(YEAR FROM timestamp)::int AS year 
        FROM pollution_levels 
        ORDER BY year DESC 
        LIMIT 10
    """)
    years_result = db.execute(years_query).fetchall()

    return {
        "cities": sorted([c[0] for c in cities]),
        "years": [y[0] for y in years_result],
        "species": species_list
    }


def get_weekly_trends(db: Session, year: int, species_names: list[str], city: str):
    """
    Highly optimized retrieval of weekly trends for a city and year.
    Ensures 52 weeks are returned for each requested species (or for 'wszystkie').
    Filters data before aggregation to ensure high performance.
    """
    is_all_birds = "wszystkie" in species_names

    if is_all_birds:
        # Aggregate all birds mode
        base_query = """
            WITH weeks AS (
                SELECT generate_series(1, 52) AS week_number
            ),
            city_stations AS (
                SELECT station_code FROM stations WHERE city = :city
            ),
            filtered_pollution AS (
                SELECT
                    EXTRACT(WEEK FROM timestamp) AS week_number,
                    AVG(value) AS avg_no2
                FROM pollution_levels
                WHERE station_code IN (SELECT station_code FROM city_stations)
                  AND EXTRACT(YEAR FROM timestamp) = :year
                  AND parameter = 'NO2'
                GROUP BY week_number
            ),
            filtered_observations AS (
                SELECT
                    EXTRACT(WEEK FROM o.timestamp) AS week_number,
                    COUNT(o.id) AS sightings_count
                FROM observations o
                WHERE o.station_code IN (SELECT station_code FROM city_stations)
                  AND EXTRACT(YEAR FROM o.timestamp) = :year
                GROUP BY week_number
            )
            SELECT
                'wszystkie' AS species_name,
                :city AS city,
                :year AS year,
                w.week_number::int,
                CASE
                    WHEN w.week_number BETWEEN 18 AND 39 THEN 'Summer/Breeding'
                    ELSE 'Winter/Heating'
                END AS season,
                COALESCE(fo.sightings_count, 0)::int AS sightings_count,
                fp.avg_no2::float AS avg_no2_exposure
            FROM weeks w
            LEFT JOIN filtered_observations fo ON w.week_number = fo.week_number
            LEFT JOIN filtered_pollution fp ON w.week_number = fp.week_number
            ORDER BY w.week_number;
        """
    else:
        # Specific species mode
        base_query = """
            WITH weeks AS (
                SELECT generate_series(1, 52) AS week_number
            ),
            requested_species AS (
                SELECT id, species_name FROM birds WHERE species_name = ANY(:species_names)
            ),
            city_stations AS (
                SELECT station_code FROM stations WHERE city = :city
            ),
            filtered_pollution AS (
                SELECT
                    EXTRACT(WEEK FROM timestamp) AS week_number,
                    AVG(value) AS avg_no2
                FROM pollution_levels
                WHERE station_code IN (SELECT station_code FROM city_stations)
                  AND EXTRACT(YEAR FROM timestamp) = :year
                  AND parameter = 'NO2'
                GROUP BY week_number
            ),
            filtered_observations AS (
                SELECT
                    b.species_name,
                    EXTRACT(WEEK FROM o.timestamp) AS week_number,
                    COUNT(o.id) AS sightings_count
                FROM observations o
                JOIN birds b ON o.bird_id = b.id
                WHERE o.station_code IN (SELECT station_code FROM city_stations)
                  AND EXTRACT(YEAR FROM o.timestamp) = :year
                  AND b.species_name = ANY(:species_names)
                GROUP BY b.species_name, week_number
            )
            SELECT
                rs.species_name,
                :city AS city,
                :year AS year,
                w.week_number::int,
                CASE
                    WHEN w.week_number BETWEEN 18 AND 39 THEN 'Summer/Breeding'
                    ELSE 'Winter/Heating'
                END AS season,
                COALESCE(fo.sightings_count, 0)::int AS sightings_count,
                fp.avg_no2::float AS avg_no2_exposure
            FROM weeks w
            CROSS JOIN requested_species rs
            LEFT JOIN filtered_observations fo ON w.week_number = fo.week_number AND rs.species_name = fo.species_name
            LEFT JOIN filtered_pollution fp ON w.week_number = fp.week_number
            ORDER BY rs.species_name, w.week_number;
        """

    params = {
        "year": year,
        "species_names": species_names,
        "city": city
    }

    query = text(base_query)
    result = db.execute(query, params).fetchall()

    trends = []
    for row in result:
        trends.append({
            "species_name": row.species_name,
            "city": row.city,
            "year": row.year,
            "week_number": row.week_number,
            "season": row.season,
            "sightings_count": row.sightings_count,
            "avg_no2_exposure": round(row.avg_no2_exposure, 2) if row.avg_no2_exposure is not None else None
        })

    return trends
