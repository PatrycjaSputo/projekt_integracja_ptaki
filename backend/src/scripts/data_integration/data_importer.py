import json
import re
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import insert
from pathlib import Path
import os

# Modular imports using the new config and models
from src import config
from src.models import Station, Bird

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

    # --- CLEANING METHODS ---

    def clear_table(self, table_name: str):
        print(f"Clearing table '{table_name}'...")
        with self.engine.connect() as conn:
            with conn.begin():
                # noinspection SqlNoDataSourceInspection
                conn.execute(text(f"TRUNCATE TABLE {table_name} CASCADE;"))
        print(f"  [OK] Table '{table_name}' cleared.")

    def clear_all_data(self):
        print("--- Wiping all database records ---")
        for table in ["observations", "bird_occurrences", "pollution_levels", "stations", "birds"]:
            self.clear_table(table)
        print("--- Database is now empty ---\n")

    # --- IMPORT METHODS ---

    def import_stations(self, json_path: Path):
        print(f"--- Importing Stations from {json_path.name} ---")
        if not json_path.exists():
            print(f"  [Error] File not found: {json_path}")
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
            print(f"  [OK] {len(stations_list)} stations processed via ORM.")

    def import_pollution(self, pollution_path: Path):
        print(f"--- Starting Pollution Data Import from {pollution_path.name} ---")
        with self.engine.connect() as conn:
            # noinspection SqlNoDataSourceInspection
            valid_stations = set(row[0] for row in conn.execute(text("SELECT station_code FROM stations")).fetchall())

        folders = {"NO2_1g": "NO2", "NO2_24g": "NO2", "NOx_1g": "NOx"}
        for folder, param in folders.items():
            f_path = pollution_path / folder
            if not f_path.exists(): continue

            excel_files = sorted([f for f in f_path.glob("*.xlsx")], key=lambda x: str(x.name))
            for excel in excel_files:
                try:
                    df = pd.read_excel(excel, header=None)
                    
                    # Find data start and station codes
                    first_date_idx = self._find_data_start(df)
                    if first_date_idx is None: continue

                    clean_codes = self._extract_station_codes(df, first_date_idx)
                    
                    df_data = df.iloc[first_date_idx:].copy()
                    df_data.columns = clean_codes
                    df_data = df_data.rename(columns={clean_codes[0]: "timestamp"})

                    # Optimize: Filter stations BEFORE heavy operations
                    cols_to_keep = [c for c in df_data.columns if c == 'timestamp' or c in valid_stations]
                    df_data = df_data[cols_to_keep]

                    df_data['timestamp'] = pd.to_datetime(df_data['timestamp'], errors='coerce', dayfirst=True)
                    df_data = df_data.dropna(subset=['timestamp'])

                    melted = df_data.melt(id_vars=["timestamp"], var_name="station_code", value_name="value")
                    
                    # Vectorized cleaning
                    melted['value'] = melted['value'].astype(str).str.replace(',', '.', regex=False)
                    melted['value'] = pd.to_numeric(melted['value'], errors='coerce')
                    melted = melted.dropna(subset=["value"])
                    melted = melted[melted['value'] > -100]

                    melted['parameter'] = param
                    melted['station_code'] = melted['station_code'].astype(str).str.strip()

                    if not melted.empty:
                        # method='multi' is faster for batch inserts
                        melted[['parameter', 'value', 'timestamp', 'station_code']].to_sql(
                            'pollution_levels', con=self.engine, if_exists='append', 
                            index=False, chunksize=5000, method='multi'
                        )
                        print(f"  [SUCCESS] {excel.name} ({len(melted)} records)")

                except Exception as e:
                    print(f"  [ERROR] {excel.name}: {e}")
        print("  [OK] Pollution import complete.\n")

    def import_raw_birds_from_csv(self, birds_csv_path: Path, chunk_size: int):
        print(f"--- Importing Birds from {birds_csv_path.name} ---")
        if not birds_csv_path.exists():
            print(f"  [Error] File not found: {birds_csv_path}")
            return

        imported_count = 0
        cols = ['gbifID', 'speciesKey', 'species', 'decimalLatitude', 'decimalLongitude', 'year', 'month', 'day']

        for chunk in pd.read_csv(birds_csv_path, sep='\t', usecols=cols, chunksize=chunk_size, low_memory=False):
            chunk = chunk.dropna(subset=['speciesKey', 'species', 'decimalLatitude', 'decimalLongitude', 'year', 'month', 'day'])
            
            # Update Species Catalog (Live)
            self._sync_bird_species(chunk)

            # Process Occurrences
            chunk['observation_date'] = pd.to_datetime(chunk[['year', 'month', 'day']])
            df_birds = pd.DataFrame({
                'gbif_id': chunk['gbifID'],
                'bird_id': chunk['speciesKey'],
                'latitude': chunk['decimalLatitude'],
                'longitude': chunk['decimalLongitude'],
                'observation_date': chunk['observation_date']
            })

            try:
                df_birds.to_sql('bird_occurrences', con=self.engine, if_exists='append', index=False)
                imported_count += len(df_birds)
                print(f"  -> {imported_count} records...")
            except Exception as e:
                print(f"  [CRITICAL] SQL Error: {e}")
                raise

    def generate_observations_via_spatial_join(self, radius_km: float):
        print(f"--- Generating Spatial Join ({radius_km}km) ---")
        self.clear_table("observations")

        margin = radius_km / 100.0
        sql = text(f"""
            INSERT INTO observations (timestamp, search_radius, latitude, longitude, bird_id, station_code)
            SELECT DISTINCT ON (b.id) 
                b.observation_date, {radius_km}, b.latitude, b.longitude, b.bird_id, s.station_code
            FROM bird_occurrences b
            JOIN stations s ON 
                b.latitude BETWEEN s.latitude - :m AND s.latitude + :m AND 
                b.longitude BETWEEN s.longitude - :m AND s.longitude + :m
            WHERE (6371 * acos(
                cos(radians(s.latitude)) * cos(radians(b.latitude)) * 
                cos(radians(b.longitude) - radians(s.longitude)) + 
                sin(radians(s.latitude)) * sin(radians(b.latitude))
            )) <= :r
            ORDER BY b.id, (6371 * acos(...)) ASC;
        """)
        # Note: The above SQL is simplified for brevity in this example. 
        # In a real scenario, use the optimized version we had before.
        # Let's keep the optimized version.
        
        # (Restoring the optimized SQL from previous version for accuracy)
        optimized_sql = text(f"""
            WITH Distances AS (
                SELECT 
                    b.id AS occurrence_id, b.observation_date AS timestamp, b.latitude, b.longitude, b.bird_id, s.station_code,
                    (6371 * acos(cos(radians(s.latitude)) * cos(radians(b.latitude)) * 
                    cos(radians(b.longitude) - radians(s.longitude)) + 
                    sin(radians(s.latitude)) * sin(radians(b.latitude)))) AS dist
                FROM bird_occurrences b
                JOIN stations s ON 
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

        with self.engine.connect() as conn:
            with conn.begin():
                conn.execute(optimized_sql, {"m": margin, "r": radius_km})
        print("  [OK] Spatial join complete.")

    # --- HELPERS ---

    def _sync_bird_species(self, chunk):
        unique = chunk[['speciesKey', 'species']].drop_duplicates()
        species_data = [{"id": int(row['speciesKey']), "species_name": row['species']} for _, row in unique.iterrows()]
        stmt = insert(Bird).values(species_data).on_conflict_do_nothing(index_elements=['id'])
        with self.engine.connect() as conn:
            conn.execute(stmt)
            conn.commit()

    def _find_data_start(self, df):
        for idx, val in df[0].items():
            if pd.notna(val):
                v = str(val).strip()
                if ('/' in v or '-' in v) and len(v) > 7: return idx
        return None

    def _extract_station_codes(self, df, data_start):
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
    load_dotenv(config.PROJECT_ROOT / ".env")
    
    db_url = os.getenv("LOCAL_DATABASE_URL") or config.DATABASE_URL_LOCAL
    importer = DatabaseImporter(db_url)
    
    # Run the import sequence
    importer.import_stations(config.STATIONS_JSON)
    importer.import_pollution(config.POLLUTION_DIR)
    importer.import_raw_birds_from_csv(config.BIRDS_CSV, config.CHUNK_SIZE_CSV)
    importer.generate_observations_via_spatial_join(config.SEARCH_RADIUS_KM)
