from sqlalchemy.orm import Session
from sqlalchemy import func, text
import bcrypt
from typing import Optional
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
    # 1. Get pollution statistics (average of daily 85th percentiles)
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
    Filters cities to only include the top 10 largest cities in Poland that are in our database.
    """


    top_cities = [
        "Warszawa", "Kraków", "Wrocław", "Łódź", "Poznań",
        "Gdańsk", "Szczecin", "Bydgoszcz", "Lublin", "Białystok"
    ]

    # Verify which of these cities are actually in our database
    available_cities = db.query(models.Station.city) \
        .filter(models.Station.city.in_(top_cities)) \
        .distinct().all()
    
    cities_list = sorted([c[0] for c in available_cities])

    # Get species with Polish names
    species = db.query(models.Bird.common_name_pl).distinct().order_by(models.Bird.common_name_pl).all()
    species_list = ["Wszystkie"] + [s[0] for s in species if s[0]]

    # Get distinct years from pollution_levels, limited to the last 10 years
    years_query = text("""
        SELECT DISTINCT EXTRACT(YEAR FROM timestamp)::int AS year 
        FROM pollution_levels 
        ORDER BY year DESC 
        LIMIT 10
    """)
    years_result = db.execute(years_query).fetchall()

    return {
        "cities": cities_list,
        "years": [y[0] for y in years_result],
        "species": species_list
    }


def get_weekly_trends(db: Session, year: int, species_names: list[str], city: str):
    """
    Highly optimized retrieval of weekly trends for a city and year.
    Ensures 52 weeks are returned for each requested species (or for 'Wszystkie').
    Correlates bird indicator species with peak (85th percentile) NO2 exposure levels.
    """

    db.connection(execution_options={"isolation_level": "REPEATABLE READ"})

    is_all_birds = "Wszystkie" in species_names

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
                'Wszystkie' AS common_name_pl,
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
        # Specific species mode - filtering by common_name_pl
        base_query = """
            WITH weeks AS (
                SELECT generate_series(1, 52) AS week_number
            ),
            requested_species AS (
                SELECT id, species_name, common_name_pl FROM birds WHERE common_name_pl = ANY(:species_names)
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
                  AND b.common_name_pl = ANY(:species_names)
                GROUP BY b.species_name, week_number
            )
            SELECT
                rs.species_name,
                rs.common_name_pl,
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
            "common_name_pl": row.common_name_pl,
            "city": row.city,
            "year": row.year,
            "week_number": row.week_number,
            "season": row.season,
            "sightings_count": row.sightings_count,
            "avg_no2_exposure": round(row.avg_no2_exposure, 2) if row.avg_no2_exposure is not None else None
        })

    return trends



def get_top_cities(db: Session):
    """
    Returns a sorted list of unique city names from the top 10 largest cities in Poland,
    filtered by what's actually available in our monitoring stations database.
    """
    top_cities = [
        "Warszawa", "Kraków", "Wrocław", "Łódź", "Poznań",
        "Gdańsk", "Szczecin", "Bydgoszcz", "Lublin", "Białystok"
    ]

    # Verify which of these cities are actually in our database
    available_cities = db.query(models.Station.city) \
        .filter(models.Station.city.in_(top_cities)) \
        .distinct().all()

    cities_list = sorted([c[0] for c in available_cities])
    return cities_list


def get_weekly_station_report(db: Session, year: int, week: int):
    """
    Retrieves map data for a specific week with high performance:
    - List of stations with their general weekly avg NO2 (from pollution_levels).
    - List of individual bird observations with coordinates.
    """
    # 1. Get stations and their general weekly avg NO2
    # We query pollution_levels directly to avoid missing data from the bird-joined view
    station_query = text("""
        WITH weekly_avg AS (
            SELECT 
                station_code, 
                AVG(value) as avg_no2
            FROM pollution_levels
            WHERE parameter = 'NO2'
              AND EXTRACT(YEAR FROM timestamp) = :year
              AND EXTRACT(WEEK FROM timestamp) = :week
            GROUP BY station_code
        )
        SELECT 
            s.station_code, 
            s.city, 
            s.latitude, 
            s.longitude,
            wa.avg_no2
        FROM stations s
        LEFT JOIN weekly_avg wa ON s.station_code = wa.station_code
    """)
    station_results = db.execute(station_query, {"year": year, "week": week}).fetchall()

    stations_list = []
    for row in station_results:
        stations_list.append({
            "station_code": row.station_code,
            "city": row.city,
            "latitude": float(row.latitude) if row.latitude else 0.0,
            "longitude": float(row.longitude) if row.longitude else 0.0,
            "avg_no2": round(float(row.avg_no2), 2) if row.avg_no2 is not None else None
        })
    # 2. Get individual observations for that week
    obs_query = text("""
        SELECT 
            o.id, 
            o.latitude, 
            o.longitude, 
            COALESCE(b.common_name_pl, b.species_name) as common_name
        FROM observations o
        JOIN birds b ON o.bird_id = b.id
        WHERE EXTRACT(YEAR FROM o.timestamp) = :year
          AND EXTRACT(WEEK FROM o.timestamp) = :week
    """)
    obs_results = db.execute(obs_query, {"year": year, "week": week}).fetchall()

    observations_list = []
    for row in obs_results:
        observations_list.append({
            "id": row.id,
            "latitude": float(row.latitude) if row.latitude else 0.0,
            "longitude": float(row.longitude) if row.longitude else 0.0,
            "common_name_pl": row.common_name
        })

    return {
        "stations": stations_list,
        "observations": observations_list
    }


def get_correlation_data(db: Session, city: str, species: str, year: int, month: Optional[int] = None):
    """
    Retrieves correlation points (NO2 vs sightings count) aggregated by day and station.
    """
    
    # Base conditions
    month_filter = "AND EXTRACT(MONTH FROM o.timestamp) = :month" if month else ""
    pol_month_filter = "AND EXTRACT(MONTH FROM timestamp) = :month" if month else ""
    
    species_filter = "AND b.common_name_pl = :species" if species and species != "Wszystkie" else ""
    
    query = f"""
        WITH city_stations AS (
            SELECT station_code FROM stations WHERE city = :city
        ),
        daily_pollution AS (
            SELECT 
                station_code,
                timestamp::date AS observation_date,
                AVG(value) AS avg_no2
            FROM pollution_levels
            WHERE station_code IN (SELECT station_code FROM city_stations)
              AND EXTRACT(YEAR FROM timestamp) = :year
              {pol_month_filter}
              AND parameter = 'NO2'
            GROUP BY station_code, observation_date
        ),
        daily_observations AS (
            SELECT 
                o.station_code,
                o.timestamp::date AS observation_date,
                COUNT(o.id) AS sightings_count
            FROM observations o
            JOIN birds b ON o.bird_id = b.id
            WHERE o.station_code IN (SELECT station_code FROM city_stations)
              AND EXTRACT(YEAR FROM o.timestamp) = :year
              {month_filter}
              {species_filter}
            GROUP BY o.station_code, observation_date
        )
        SELECT 
            COALESCE(pol.station_code, obs.station_code) AS station_code,
            COALESCE(pol.avg_no2, 0.0)::float AS avg_no2,
            COALESCE(obs.sightings_count, 0)::int AS sightings_count,
            TO_CHAR(COALESCE(pol.observation_date, obs.observation_date), 'YYYY-MM-DD') AS date_label
        FROM daily_pollution pol
        FULL OUTER JOIN daily_observations obs 
            ON pol.station_code = obs.station_code AND pol.observation_date = obs.observation_date
        WHERE pol.avg_no2 IS NOT NULL AND pol.avg_no2 > 0
    """
    
    params = {"city": city, "year": year}
    if month:
        params["month"] = month
    if species and species != "Wszystkie":
        params["species"] = species

    results = db.execute(text(query), params).fetchall()
    
    points = []
    for row in results:
        points.append({
            "station_code": row.station_code,
            "avg_no2": round(row.avg_no2, 2) if row.avg_no2 is not None else 0.0,
            "sightings_count": row.sightings_count,
            "date_label": row.date_label
        })
        
    return points

