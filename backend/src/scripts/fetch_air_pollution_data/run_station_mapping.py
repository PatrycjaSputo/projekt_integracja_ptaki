import json
from src import config
from .pollution_analyzer import PollutionAnalyzer
from .metadata_manager import MetadataManager

def run_task():
    """
    Main execution pipeline for mapping station codes to GIOŚ metadata.
    Uses centralized configuration for paths.
    """
    
    # Paths from src.config
    pollution_data_dir = config.POLLUTION_DIR
    # We might need a direct path to metadata.xlsx if not in config
    metadata_file = pollution_data_dir / "stations_metadata.xlsx"
    output_file = config.STATIONS_JSON

    print(f"Project Root: {config.PROJECT_ROOT}")

    # 1. Extract codes from Excel headers
    analyzer = PollutionAnalyzer(pollution_data_dir)
    codes_with_pollutants = analyzer.extract_codes_with_pollutants()

    if not codes_with_pollutants:
        print("Error: No station codes found in Excel files.")
        return

    print(f"Found {len(codes_with_pollutants)} unique station codes.")

    # 2. Load metadata and map
    manager = MetadataManager(metadata_file)
    manager.load_master_metadata()

    final_map = {}
    success_count = 0

    print("Mapping codes to metadata...")
    for code, pollutants in sorted(codes_with_pollutants.items()):
        info = manager.resolve_station_info(code)
        info["measured_pollutants"] = sorted(list(pollutants))
        final_map[code] = info
        if info["name"]:
            success_count += 1

    # 3. Save to JSON
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_map, f, ensure_ascii=False, indent=4)

    print(f"\nSuccessfully mapped {success_count} / {len(codes_with_pollutants)} stations.")
    print(f"Output: {output_file}")

if __name__ == "__main__":
    run_task()
