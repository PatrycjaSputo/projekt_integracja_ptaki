import json
from pathlib import Path
from pollution_analyzer import PollutionAnalyzer
from metadata_manager import MetadataManager

def run_task():
    """
    Main execution pipeline for extracting station codes from raw Excel files
    and matching them with official GIOŚ metadata to retrieve coordinates.
    The final merged data is saved as a JSON file.
    """

    # Establish absolute paths
    current_dir = Path(__file__).resolve().parent
    backend_root = current_dir.parent.parent

    pollution_data_dir = backend_root / "data" / "air_pollution"
    metadata_file = pollution_data_dir / "stations_metadata.xlsx"

    # Output JSON file path
    output_file = pollution_data_dir / "mapped_stations.json"

    print(f"Working Directory: {backend_root}")

    # 1. Read directly from 1g and 24g Excel headers
    analyzer = PollutionAnalyzer(pollution_data_dir)
    codes_with_pollutants = analyzer.extract_codes_with_pollutants()

    if not codes_with_pollutants:
        print("Error: No station codes found in Excel files.")
        return

    print(f"Found {len(codes_with_pollutants)} valid station codes.")

    # 2. Load metadata and perform mapping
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
            # Uncomment to debug unmatched station codes
            # print(f"  [NOT FOUND] {code}")
            pass

    # 3. Save the results to a JSON file
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_map, f, ensure_ascii=False, indent=4)

    print(f"\nTask Finished!")
    print(f"Successfully mapped {success_count} out of {len(codes_with_pollutants)} codes.")
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    run_task()