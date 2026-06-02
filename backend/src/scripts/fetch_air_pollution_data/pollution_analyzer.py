import pandas as pd
from pathlib import Path
from typing import Dict, Set

class PollutionAnalyzer:
    """
    Class responsible for scanning multiple Excel files and extracting
    unique station codes along with the specific pollutants they measure.
    """
    def __init__(self, data_path: Path):
        """
        Initializes the analyzer with the root data path.

        Args:
            data_path (Path): Path pointing to the directory containing pollution subfolders.
        """
        self.data_path = data_path
        # Mapping folder names to the respective pollutant tag
        self.folders_map = {
            "NO2_1g": "NO2",
            "NO2_24g": "NO2",
            "NOx_1g": "NOx"
        }

    def extract_codes_with_pollutants(self) -> Dict[str, Set[str]]:
        """
        Scans all files inside the defined subfolders, reading only the headers
        to extract station codes.

        Returns:
            Dict[str, Set[str]]: A dictionary mapping station codes to a set of measured pollutants.
        """
        code_pollutants = {}

        for folder, pollutant in self.folders_map.items():
            target_path = self.data_path / folder
            if not target_path.exists():
                print(f"[Warning] Folder missing or empty: {folder}")
                continue

            print(f"Scanning Excel headers in: {folder} for {pollutant}...")
            for excel_file in target_path.glob("*.xlsx"):
                try:
                    # Some files have codes in the first row, others in the second or third.
                    # We read first 10 rows to be safe and search for valid codes.
                    df_header = pd.read_excel(excel_file, nrows=10, header=None)
                    
                    for row_idx in range(len(df_header)):
                        row = df_header.iloc[row_idx]
                        for val in row:
                            name = str(val).strip()
                            # Process if valid and not a technical column
                            if name and len(name) > 3 and not self._is_technical(name):
                                if name not in code_pollutants:
                                    code_pollutants[name] = set()
                                code_pollutants[name].add(pollutant)
                except Exception as e:
                    print(f"  [Error] Failed to read {excel_file.name}: {e}")
                    continue

        return code_pollutants

    def _is_technical(self, name: str) -> bool:
        """
        Checks if a given column name is a technical column (e.g., Date, Index, Average)
        rather than an actual station code.
        """
        # Block columns that consist only of digits (e.g., "1", "10") or decimal points (e.g., "1.1")
        name_clean = name.replace(".", "").strip()
        if name_clean.isdigit():
            return True

        # Common Polish words used for non-station data columns
        # We use a set of exact matches or very specific prefixes to avoid blocking city codes (like 'al' in Białystok codes)
        ignored_exact = {"czas", "data", "nr", "lp", "index", "rok", "średnia", "suma", "numer", "parametr", "kod stacji", "wskaźnik", "jednostka", "kod stanowiska", "czas pomiaru"}

        name_lower = name.lower()
        if name_lower in ignored_exact:
            return True

        if "unnamed" in name_lower:
            return True

        return False