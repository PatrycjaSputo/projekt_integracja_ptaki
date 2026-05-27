import json
import os
import re
import pandas as pd
import yaml
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from pathlib import Path


class DatabaseImporter:
    """
    Modular Data Importer for PostgreSQL.
    Reads configuration from config.yaml and connects to DB via .env secrets.
    """

    def __init__(self, database_url: str):
        self.engine = create_engine(database_url)

        # GBIF TaxonKeys for the selected urban indicator species
        # GBIF TaxonKeys - Updated to catch exact IDs present in your CSV file
        # GBIF TaxonKeys for the selected urban indicator species (Latin names only)
        self.bird_species = [
            {"id": 5231190, "species_name": "Passer domesticus"},
            {"id": 2487879, "species_name": "Cyanistes caeruleus"},
            {"id": 5228676, "species_name": "Apus apus"},
            {"id": 9705453, "species_name": "Parus major"},
            {"id": 2490719, "species_name": "Turdus merula"},
            {"id": 2482513, "species_name": "Corvus frugilegus"},
            {"id": 5229490, "species_name": "Pica pica"},
            {"id": 2495414, "species_name": "Columba livia"},
            {"id": 9809229, "species_name": "Sturnus vulgaris"},
            {"id": 2484916, "species_name": "Sitta europaea"},
            {"id": 2495455, "species_name": "Columba palumbus"}
        ]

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

    def clear_bird_occurrences(self):
        """Wipes only raw GBIF bird occurrences and their spatial joins."""
        print("--- Wiping only bird occurrence data ---")
        self.clear_table("observations")
        self.clear_table("bird_occurrences")

    # --- IMPORT METHODS ---

    def import_bird_species(self):
        print("\n--- Importing Bird Species Catalog ---")
        pd.DataFrame(self.bird_species).to_sql('birds', con=self.engine, if_exists='append', index=False)
        print("  [OK] Bird species catalog imported.\n")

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
            df = pd.DataFrame(stations_list).drop_duplicates(subset=['station_code'])
            df.to_sql('stations', con=self.engine, if_exists='append', index=False)
            print(f"  [OK] {len(df)} stations imported.\n")

    def import_pollution(self, pollution_path: Path):
        print("--- Starting Pollution Data Import ---")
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

                    first_date_idx = None
                    for idx, val in df[0].items():
                        if pd.notna(val):
                            val_str = str(val).strip()
                            if ('/' in val_str or '-' in val_str) and len(val_str) > 7:
                                first_date_idx = idx
                                break

                    if first_date_idx is None: continue

                    raw_codes = []
                    for idx in range(first_date_idx):
                        if str(df.iloc[idx, 0]).strip().lower() == "kod stacji":
                            raw_codes = df.iloc[idx].fillna("").astype(str).tolist()
                            break

                    if not raw_codes:
                        row0 = df.iloc[0].fillna("").astype(str).tolist()
                        row1 = df.iloc[1].fillna("").astype(str).tolist()
                        prefixes = ("Ds", "Mz", "Wp", "Pm", "Sl", "Kp", "Lu", "Mp", "Op", "Pd", "Pk", "Sk", "Wm", "Zp",
                                    "Ld")
                        if any(c.startswith(prefixes) for c in row0):
                            raw_codes = row0
                        elif any(c.startswith(prefixes) for c in row1):
                            raw_codes = row1
                        else:
                            raw_codes = df.iloc[first_date_idx - 1].fillna("").astype(str).tolist()

                    clean_codes = []
                    for c in raw_codes:
                        c_clean = re.sub(r'-(NOx|NO2|NO|O3|PM10|PM2\.5|CO|SO2).*$', '', c.strip(), flags=re.IGNORECASE)
                        clean_codes.append(c_clean)

                    df_data = df.iloc[first_date_idx:].copy()
                    df_data.columns = clean_codes
                    df_data = df_data.rename(columns={clean_codes[0]: "timestamp"})

                    df_data['timestamp'] = pd.to_datetime(df_data['timestamp'], errors='coerce', dayfirst=True)
                    df_data = df_data.dropna(subset=['timestamp'])

                    melted = df_data.melt(id_vars=["timestamp"], var_name="station_code", value_name="value")
                    melted['value'] = melted['value'].apply(
                        lambda x: str(x).replace(',', '.') if isinstance(x, str) else x)
                    melted['value'] = pd.to_numeric(melted['value'], errors='coerce')
                    melted = melted.dropna(subset=["value"])
                    melted = melted[melted['value'] > -100]

                    melted['parameter'] = param
                    melted['station_code'] = melted['station_code'].astype(str).str.strip()

                    melted = melted[melted['station_code'].isin(valid_stations)]

                    if not melted.empty:
                        melted[['parameter', 'value', 'timestamp', 'station_code']].to_sql(
                            'pollution_levels', con=self.engine, if_exists='append', index=False, chunksize=5000
                        )
                        print(f"  [SUCCESS] {excel.name} imported.")

                    del df, df_data, melted

                except Exception as e:
                    print(f"  [CRITICAL ERROR] File {excel.name}: {e}")
        print("  [OK] Pollution data import completed.\n")

    def import_raw_birds_from_csv(self, birds_csv_path: Path, csv_chunk_size: int = 50000):
        print(f"\n--- Importing Raw Bird Occurrences from {birds_csv_path.name} ---")
        if not birds_csv_path.exists():
            print(f"  [Error] File not found: {birds_csv_path}")
            return

        valid_birds = {b['id'] for b in self.bird_species}
        imported_count = 0

        cols_to_use = ['gbifID', 'speciesKey', 'decimalLatitude', 'decimalLongitude', 'year', 'month', 'day']

        for chunk in pd.read_csv(birds_csv_path, sep='\t', usecols=cols_to_use, chunksize=csv_chunk_size,
                                 low_memory=False):
            chunk = chunk.dropna(subset=['decimalLatitude', 'decimalLongitude', 'year', 'month', 'day'])
            chunk['observation_date'] = pd.to_datetime(chunk[['year', 'month', 'day']])
            chunk = chunk[chunk['speciesKey'].isin(valid_birds)]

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
                print(f"  -> Inserted {imported_count} records so far...")
            except Exception as e:
                print(f"  [ERROR] Failed to insert chunk into 'bird_occurrences': {e}")
                raise

        print(f"  [OK] Total {imported_count} bird occurrences imported.")

    def generate_observations_via_spatial_join(self, target_radius_km: float):
        print(f"\n--- Generating Spatial Observations (Radius: {target_radius_km}km) ---")
        self.clear_table("observations")

        # Mathematical optimization
        # search in square first
        approx_degree_margin = target_radius_km / 100.0

        # noinspection SqlNoDataSourceInspection
        sql_query = text(f"""
            WITH Distances AS (
                SELECT 
                    b.id AS occurrence_id,
                    b.observation_date AS timestamp,
                    b.latitude,
                    b.longitude,
                    b.bird_id,
                    s.station_code,
                    (6371 * acos(
                        cos(radians(s.latitude)) * cos(radians(b.latitude)) * 
                        cos(radians(b.longitude) - radians(s.longitude)) + 
                        sin(radians(s.latitude)) * sin(radians(b.latitude))
                    )) AS distance_km
                FROM bird_occurrences b
                -- OPTIMIZATION: Bounding Box pre-filter instead of CROSS JOIN.
                -- This instantly rejects 99% of bird-station pairs without heavy math.
                JOIN stations s ON 
                    b.latitude BETWEEN (s.latitude - {approx_degree_margin}) AND (s.latitude + {approx_degree_margin})
                    AND 
                    b.longitude BETWEEN (s.longitude - {approx_degree_margin}) AND (s.longitude + {approx_degree_margin})
            ),
            RankedDistances AS (
                SELECT 
                    timestamp,
                    distance_km AS search_radius,
                    latitude,
                    longitude,
                    bird_id,
                    station_code,
                    ROW_NUMBER() OVER(PARTITION BY occurrence_id ORDER BY distance_km ASC) as rank
                FROM Distances
                WHERE distance_km <= {target_radius_km}
            )
            INSERT INTO observations (timestamp, search_radius, latitude, longitude, bird_id, station_code)
            SELECT timestamp, search_radius, latitude, longitude, bird_id, station_code
            FROM RankedDistances
            WHERE rank = 1;
        """)

        with self.engine.connect() as conn:
            with conn.begin():
                conn.execute(sql_query)
        print("  [OK] Spatial join complete. 'observations' table populated.")


# ==========================================
# EXECUTION BLOCK
# ==========================================
if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    backend_root = script_dir.parent.parent

    # Load environment variables (Database URL)
    load_dotenv(backend_root / ".env")
    env_db_url = os.getenv("LOCAL_DATABASE_URL")

    if not env_db_url:
        print("Error: LOCAL_DATABASE_URL not found in .env file!")
        exit(1)

    # Load file paths and settings from YAML config
    config_path = backend_root / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    pollution_dir = backend_root / config["data_paths"]["pollution_dir"]
    stations_json = backend_root / config["data_paths"]["stations_json"]
    birds_csv = backend_root / config["data_paths"]["birds_csv"]

    radius_km = float(config["processing_settings"]["search_radius_km"])
    chunk_size = int(config["processing_settings"]["chunk_size_csv"])

    print("Loaded configuration from config.yaml successfully.\n")

    importer = DatabaseImporter(env_db_url)

    # --- CONTROL PANEL ---
    # To rebuild only the bird data (keeping stations and pollution intact),
    # we first wipe the old bird records from the database:
    importer.clear_bird_occurrences()

    # (These steps are commented out because we already imported stations and pollution)
    importer.import_bird_species()
    # importer.import_stations(stations_json)
    # importer.import_pollution(pollution_dir)

    # 1. Read the GBIF CSV file and push raw bird occurrences into the database
    importer.import_raw_birds_from_csv(birds_csv, csv_chunk_size=chunk_size)

    # 2. Command the database to execute a spatial join, linking birds to the nearest station
    importer.generate_observations_via_spatial_join(target_radius_km=radius_km)