import json
import re
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import insert
from pathlib import Path
import os
import io
from src import config
from src.config import logger
from src.models import Station, Bird, BirdOccurrence

class DatabaseImporter:
    """
    Modular Data Importer for PostgreSQL.
    Uses ORM models and centralized configuration.
    """

    def __init__(self, engine_or_url):
        if not engine_or_url:
            raise ValueError("Engine or Database URL must be provided.")
        
        if isinstance(engine_or_url, str):
            self.engine = create_engine(engine_or_url)
        else:
            self.engine = engine_or_url

        # Load bird species mapping (scientific -> polish)
        self.bird_mapping = {}
        mapping_path = config.SPECIES_MAPPING_JSON
        if mapping_path.exists():
            with open(mapping_path, "r", encoding="utf-8") as f:
                mapping_list = json.load(f)
                self.bird_mapping = {item["species_name"]: item["common_name_pl"] for item in mapping_list}
        else:
            logger.warning(f"Species mapping file not found at {mapping_path}")

    # --- CLEANING METHODS ---

    def clear_table(self, table_name: str):
        logger.info(f"Clearing table '{table_name}'...")
        with self.engine.connect() as conn:
            with conn.begin():
                # noinspection SqlNoDataSourceInspection
                conn.execute(text(f"TRUNCATE TABLE {table_name} CASCADE;"))
        logger.info(f"  [OK] Table '{table_name}' cleared.")

    def clear_all_data(self):
        logger.info("--- Wiping all database records ---")
        for table in ["observations", "bird_occurrences", "pollution_levels", "stations", "birds"]:
            self.clear_table(table)
        logger.info("--- Database is now empty ---")

    # --- IMPORT METHODS ---

    def import_stations(self, json_path: Path):
        logger.info(f"--- Importing Stations from {json_path.name} ---")
        if not json_path.exists():
            logger.error(f"  [Error] File not found: {json_path}")
            return

        with open(json_path, "r", encoding="utf-8") as f:
            stations_data = json.load(f)

        stations_list = [
            {"station_code": k, "city": v["city"], "latitude": v["lat"], "longitude": v["lon"]}
            for k, v in stations_data.items() if v.get("name") and v.get("lat")
        ]

        if stations_list:
            stmt = insert(Station).values(stations_list)
            stmt = stmt.on_conflict_do_nothing(index_elements=['station_code'])
            
            with self.engine.connect() as conn:
                conn.execute(stmt)
                conn.commit()
            logger.info(f"  [OK] {len(stations_list)} stations processed via ORM.")

    def import_pollution(self, pollution_path: Path):
        logger.info(f"--- Starting Pollution Data Import from {pollution_path.name} ---")
        
        with self.engine.connect() as conn:
            valid_stations = set(row[0] for row in conn.execute(text("SELECT station_code FROM stations")).fetchall())

        # We load hourly data (1g) and aggregate it into daily 85th percentiles to match bird sightings granularity.
        # This highlights peak pollution periods.
        # This provides much better data coverage than relying only on the sparse 24g files.
        folders = {"NO2_1g": "NO2", "NO2_24g": "NO2", "NOx_1g": "NOx"}
        
        import datetime
        current_year = datetime.datetime.now().year
        year_threshold = current_year - 10

        for folder, param in folders.items():
            f_path = pollution_path / folder
            if not f_path.exists(): continue

            # Filter files to only include the last 10 years based on filename (e.g., '2023_NO2_1g.xlsx')
            excel_files = []
            for f in f_path.glob("*.xlsx"):
                match = re.search(r'(\d{4})', f.name)
                if match:
                    file_year = int(match.group(1))
                    if file_year >= year_threshold:
                        excel_files.append(f)
            
            excel_files = sorted(excel_files, key=lambda x: str(x.name))
            total_files = len(excel_files)

            for i, excel in enumerate(excel_files, 1):
                try:
                    logger.info(f"  [{folder}] Processing {i}/{total_files}: {excel.name}...")
                    # Use 'calamine' engine for fast Excel reading
                    df = pd.read_excel(excel, header=None, engine="calamine")
                    
                    first_date_idx = self._find_data_start(df)
                    if first_date_idx is None: 
                        logger.warning(f"\tSkipped {excel.name} (no data start found).")
                        continue

                    clean_codes = self._extract_station_codes(df, first_date_idx)
                    df_data = df.iloc[first_date_idx:].copy()
                    df_data.columns = clean_codes
                    df_data = df_data.rename(columns={clean_codes[0]: "timestamp"})

                    # Filter stations early
                    cols_to_keep = [c for c in df_data.columns if c == 'timestamp' or c in valid_stations]
                    df_data = df_data[cols_to_keep]

                    df_data['timestamp'] = pd.to_datetime(df_data['timestamp'], errors='coerce', dayfirst=True)
                    df_data = df_data.dropna(subset=['timestamp'])

                    melted = df_data.melt(id_vars=["timestamp"], var_name="station_code", value_name="value")
                    
                    # Efficient cleaning
                    melted['value'] = pd.to_numeric(melted['value'].astype(str).str.replace(',', '.', regex=False), errors='coerce')
                    melted = melted.dropna(subset=["value"])
                    melted = melted[melted['value'] > -100]
                    
                    # --- AGGREGATION LOGIC ---
                    # If we are loading hourly (1g) data (e.g., NO2_1g, NOx_1g), aggregate to daily 85th percentiles immediately.
                    # This ensures we have dense data but keep daily granularity for birds, while highlighting peak pollution.
                    if "_1g" in folder:
                        melted['timestamp'] = melted['timestamp'].dt.normalize()
                        melted = melted.groupby(['timestamp', 'station_code'], as_index=False).agg({'value': lambda x: x.quantile(0.85)})
                    
                    melted['parameter'] = param
                    melted['station_code'] = melted['station_code'].astype(str).str.strip()

                    if not melted.empty:
                        # Use Postgres COPY via StringIO for maximum insert speed
                        output = io.StringIO()
                        melted[['parameter', 'value', 'timestamp', 'station_code']].to_csv(
                            output, sep='\t', header=False, index=False
                        )
                        output.seek(0)
                        
                        raw_conn = self.engine.raw_connection()
                        try:
                            with raw_conn.cursor() as cursor:
                                cursor.copy_from(output, 'pollution_levels', sep='\t', 
                                               columns=['parameter', 'value', 'timestamp', 'station_code'])
                            raw_conn.commit()
                            logger.info(f"    Done ({len(melted)} records).")
                        finally:
                            raw_conn.close()
                    else:
                        logger.info(f"    Done (0 records).")

                except Exception as e:
                    logger.error(f"    [ERROR] {excel.name}: {e}")
        logger.info("--- Optimized pollution import complete ---")

    def import_raw_birds_from_csv(self, birds_csv_path: Path, chunk_size: int):
        from sqlalchemy.dialects.postgresql import insert as pg_insert
        logger.info(f"--- Importing Birds from {birds_csv_path.name} ---")
        if not birds_csv_path.exists():
            logger.error(f"  [Error] File not found: {birds_csv_path}")
            return

        imported_count = 0
        cols = ['gbifID', 'speciesKey', 'species', 'decimalLatitude', 'decimalLongitude', 'year', 'month', 'day']

        for chunk in pd.read_csv(birds_csv_path, sep='\t', usecols=cols, chunksize=chunk_size, low_memory=False):
            chunk = chunk.dropna(subset=['speciesKey', 'species', 'decimalLatitude', 'decimalLongitude', 'year', 'month', 'day'])
            
            # Update Species Catalog (Live)
            self._sync_bird_species(chunk)

            # Process Occurrences
            chunk['observation_date'] = pd.to_datetime(chunk[['year', 'month', 'day']])
            records = [
                {
                    'gbif_id': int(row['gbifID']),
                    'bird_id': int(row['speciesKey']),
                    'latitude': float(row['decimalLatitude']),
                    'longitude': float(row['decimalLongitude']),
                    'observation_date': row['observation_date']
                }
                for _, row in chunk.iterrows()
            ]

            try:
                if records:
                    stmt = pg_insert(BirdOccurrence).values(records)
                    stmt = stmt.on_conflict_do_nothing(index_elements=['gbif_id'])
                    
                    with self.engine.connect() as conn:
                        conn.execute(stmt)
                        conn.commit()
                    
                    imported_count += len(records)
                    logger.info(f"  -> {imported_count} records processed (upsert)...")
            except Exception as e:
                logger.error(f"  [CRITICAL] SQL Error during bird import: {e}")
                raise

    def generate_observations_via_spatial_join(self, radius_km: float):
        logger.info(f"--- Generating Spatial Join ({radius_km}km) ---")
        
        # Ensure indexes exist for performance (if create_all didn't add them to existing tables)
        with self.engine.connect() as conn:
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stations_lat ON stations (latitude)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stations_lon ON stations (longitude)"))
            conn.commit()

        self.clear_table("observations")

        # Get all stations to process them in chunks
        with self.engine.connect() as conn:
            stations = [row[0] for row in conn.execute(text("SELECT station_code FROM stations")).fetchall()]
        
        total_stations = len(stations)
        chunk_size = 50  # Process 50 stations at a time
        margin = radius_km / 100.0
        
        logger.info(f"Processing join for {total_stations} stations in chunks of {chunk_size}...")

        # Optimized SQL template for a batch of stations
        batch_sql = text(f"""
            WITH Distances AS (
                SELECT 
                    b.id AS occurrence_id, b.observation_date AS timestamp, b.latitude, b.longitude, b.bird_id, s.station_code,
                    (6371 * acos(cos(radians(s.latitude)) * cos(radians(b.latitude)) * 
                    cos(radians(b.longitude) - radians(s.longitude)) + 
                    sin(radians(s.latitude)) * sin(radians(b.latitude)))) AS dist
                FROM bird_occurrences b
                JOIN stations s ON 
                    s.station_code = ANY(:codes) AND
                    b.latitude BETWEEN s.latitude - :m AND s.latitude + :m AND 
                    b.longitude BETWEEN s.longitude - :m AND s.longitude + :m
            ),
            Ranked AS (
                SELECT timestamp, :r as search_radius, latitude, longitude, bird_id, station_code,
                       ROW_NUMBER() OVER(PARTITION BY occurrence_id ORDER BY dist ASC) as rank
                FROM Distances WHERE dist <= :r
            )
            INSERT INTO observations (timestamp, search_radius, latitude, longitude, bird_id, station_code)
            SELECT timestamp, search_radius, latitude, longitude, bird_id, station_code FROM Ranked WHERE rank = 1;
        """)

        for i in range(0, total_stations, chunk_size):
            batch_codes = stations[i : i + chunk_size]
            with self.engine.connect() as conn:
                with conn.begin():
                    conn.execute(batch_sql, {"codes": batch_codes, "m": margin, "r": radius_km})
            
            progress = min(i + chunk_size, total_stations)
            logger.info(f"  Progress: {progress}/{total_stations} stations joined.")

        logger.info("  [OK] Spatial join complete.")

    # --- HELPERS ---

    def _sync_bird_species(self, chunk):
        unique = chunk[['speciesKey', 'species']].drop_duplicates()
        species_data = []
        for _, row in unique.iterrows():
            species_name = row['species']
            common_name_pl = self.bird_mapping.get(species_name)
            species_data.append({
                "id": int(row['speciesKey']), 
                "species_name": species_name,
                "common_name_pl": common_name_pl
            })
            
        stmt = insert(Bird).values(species_data)
        stmt = stmt.on_conflict_do_update(
            index_elements=['id'],
            set_={'common_name_pl': stmt.excluded.common_name_pl}
        )
        with self.engine.connect() as conn:
            conn.execute(stmt)
            conn.commit()

    @staticmethod
    def _find_data_start(df):
        for idx, val in df[0].items():
            if pd.notna(val):
                v = str(val).strip()
                if ('/' in v or '-' in v) and len(v) > 7: return idx
        return None

    @staticmethod
    def _extract_station_codes(df, data_start):
        raw = []
        for idx in range(data_start):
            if str(df.iloc[idx, 0]).strip().lower() == "kod stacji":
                raw = df.iloc[idx].fillna("").astype(str).tolist()
                break
        if not raw:
            raw = df.iloc[data_start - 1].fillna("").astype(str).tolist()
        return [re.sub(r'-(NOx|NO2|NO|O3|PM10|PM2\.5|CO|SO2).*$', '', c.strip(), flags=re.IGNORECASE) for c in raw]

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    db_url = os.getenv("LOCAL_DATABASE_URL") or config.DATABASE_URL_LOCAL
    importer = DatabaseImporter(db_url)
    
    # Run the import sequence
    importer.import_stations(config.STATIONS_JSON)
    importer.import_pollution(config.POLLUTION_DIR)
    importer.import_raw_birds_from_csv(config.BIRDS_CSV, config.CHUNK_SIZE_CSV)
    importer.generate_observations_via_spatial_join(config.SEARCH_RADIUS_KM)
