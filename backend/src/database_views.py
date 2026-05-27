from sqlalchemy import text

# Dictionary containing all views to be created on startup
DATABASE_VIEWS = {
    "v_weekly_bird_pollution_trends": """
                                      CREATE
                                      OR REPLACE VIEW v_weekly_bird_pollution_trends AS
                                      SELECT b.species_name,
                                             s.station_code, -- Unikalny kod
                                             s.city,
                                             EXTRACT(YEAR FROM o.timestamp) as year,
    EXTRACT(WEEK FROM o.timestamp) as week_number,
    CASE
        WHEN EXTRACT(WEEK FROM o.timestamp) BETWEEN 18 AND 39 THEN 'Summer/Breeding'
        ELSE 'Winter/Heating'
                                      END
                                      as season,
    COUNT(o.id) as sightings_count,
    ROUND(AVG(p.value)::numeric, 2) as avg_no2_exposure
FROM observations o
JOIN birds b ON o.bird_id = b.id
JOIN stations s ON o.station_code = s.station_code
JOIN pollution_levels p ON o.station_code = p.station_code
     AND p.timestamp::date = o.timestamp::date
WHERE p.parameter = 'NO2'
GROUP BY b.species_name, s.station_code, s.city, year, week_number;
                                      """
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
