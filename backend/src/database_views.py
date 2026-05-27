from sqlalchemy import text

# Dictionary containing all views to be created on startup
DATABASE_VIEWS = {
    "v_weekly_bird_pollution_trends": """
        CREATE OR REPLACE VIEW v_weekly_bird_pollution_trends AS
        WITH daily_no2 AS (
            SELECT
                station_code,
                timestamp::date AS day,
                AVG(value) AS avg_no2
            FROM pollution_levels
            WHERE parameter = 'NO2'
            GROUP BY station_code, timestamp::date
        )
        SELECT
            b.species_name,
            s.station_code,
            s.city,
            EXTRACT(YEAR FROM o.timestamp) AS year,
            EXTRACT(WEEK FROM o.timestamp) AS week_number,
            CASE
                WHEN EXTRACT(WEEK FROM o.timestamp) BETWEEN 18 AND 39 THEN 'Summer/Breeding'
                ELSE 'Winter/Heating'
            END AS season,
            COUNT(o.id) AS sightings_count,
            ROUND(AVG(d.avg_no2)::numeric, 2) AS avg_no2_exposure
        FROM observations o
        JOIN birds b ON o.bird_id = b.id
        JOIN stations s ON o.station_code = s.station_code
        JOIN daily_no2 d
            ON o.station_code = d.station_code
            AND o.timestamp::date = d.day
        GROUP BY b.species_name, s.station_code, s.city, year, week_number;
    """
}
}


def create_db_views(engine):
    """
    Iterates through the views dictionary and executes the SQL
    against the provided database engine.
    """
    print("Ensuring database views exist...")
    with engine.connect() as conn:
        with conn.begin():
            for view_name, sql in DATABASE_VIEWS.items():
                conn.execute(text(sql))
                print(f"  [OK] View '{view_name}' created/updated.")
