import json
from pathlib import Path
from pollution_analyzer import PollutionAnalyzer
from metadata_manager import MetadataManager

def run_task():
    current_dir = Path(__file__).resolve().parent
    backend_root = current_dir.parent.parent

    pollution_data_dir = backend_root / "data" / "air_pollution"
    metadata_file = pollution_data_dir / "stations_metadata.xlsx"

    output_file = pollution_data_dir / "mapped_stations.json"

    print(f"Working Directory: {backend_root}")

    # 1. Read directly from 1g and 24g Excel headers
    analyzer = PollutionAnalyzer(pollution_data_dir)
    codes_with_pollutants = analyzer.extract_codes_with_pollutants()

    if not codes_with_pollutants:
        print("Error: No station codes found in Excel files.")
        return

    print(f"Found {len(codes_with_pollutants)} valid station codes.")

    # 2. Match with metadata
    manager = MetadataManager(metadata_file)
    manager.load_master_metadata()

    final_map = {}
    success_count = 0

    print("Mapping codes to metadata...")
    for code, pollutants in sorted(codes_with_pollutants.items()):
        info = manager.resolve_station_info(code)

        # Assign pollutants [NO2, NOx] based on the scanned folders
        info["measured_pollutants"] = sorted(list(pollutants))

        final_map[code] = info
        if info["name"]:
            success_count += 1
        else:
            # Leave empty to keep console output clean
            pass

    # 3. Save purely to mapped_stations.json
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_map, f, ensure_ascii=False, indent=4)

    print(f"\nTask Finished!")
    print(f"Successfully mapped {success_count} out of {len(codes_with_pollutants)} codes.")
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    run_task()