import pandas as pd
from pathlib import Path
from typing import Dict, Set

class PollutionAnalyzer:
    def __init__(self, data_path: Path):
        self.data_path = data_path
        # Mapping folder names to the respective pollutant tag
        self.folders_map = {
            "NO2_1g": "NO2",
            "NO2_24g": "NO2",
            "NOx_1g": "NOx"
        }

    def extract_codes_with_pollutants(self) -> Dict[str, Set[str]]:
        code_pollutants = {}

        for folder, pollutant in self.folders_map.items():
            target_path = self.data_path / folder
            if not target_path.exists():
                print(f"[Warning] Folder missing or empty: {folder}")
                continue

            print(f"Scanning Excel headers in: {folder} for {pollutant}...")
            for excel_file in target_path.glob("*.xlsx"):
                try:
                    df = pd.read_excel(excel_file, nrows=0)
                    for column in df.columns:
                        name = str(column).strip()
                        if name and not self._is_technical(name):
                            if name not in code_pollutants:
                                code_pollutants[name] = set()
                            code_pollutants[name].add(pollutant)
                except Exception as e:
                    print(f"  [Error] Failed to read {excel_file.name}: {e}")
                    continue

        return code_pollutants

    def _is_technical(self, name: str) -> bool:
        # Ignore numeric-only columns like "1", "10" or 1.
        if name.replace(".", "").isdigit():
            return True

        ignored = ["czas", "data", "nr", "unnamed", "lp", "index", "rok", "średnia", "suma", "numer", "parametr"]
        return any(key in name.lower() for key in ignored)