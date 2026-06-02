import pandas as pd
import re
import difflib
from pathlib import Path
from typing import Dict, Any, Optional


class MetadataManager:
    """
    Manager for station metadata. Uses aggressive fuzzy matching, city aliases, and hardcoded exceptions to match historical station codes with their geographical coordinates and official names.
    """

    def __init__(self, metadata_path: Path):
        """
        Initializes the MetadataManager.

        Args:
            metadata_path (Path): Path to the official GIOŚ metadata Excel file.
        """
        self.metadata_path = metadata_path
        self.registry = {}
        self.normalized_registry = {}

        # Hardcoded exceptions specifically addressing anomalies inside historical datasets
        # (e.g., ARMAAG Foundation stations in the Pomerania region)
        self.armaag_exceptions = {
            "Pm.a01a": {"name": "Gdańsk, ul. Powstańców Warszawskich", "city": "Gdańsk", "lat": 54.353196,
                        "lon": 18.635267},
            "Pm.a03a": {"name": "Gdańsk, ul. Wyzwolenia", "city": "Gdańsk", "lat": 54.400788, "lon": 18.657332},
            "Pm.a04a": {"name": "Gdynia, ul. Porębskiego", "city": "Gdynia", "lat": 54.560836, "lon": 18.493331},
            "Pm.a08a": {"name": "Gdańsk, ul. Leczkowa", "city": "Gdańsk", "lat": 54.380139, "lon": 18.619766},
            "PmGdaLeczkow": {"name": "Gdańsk, ul. Leczkowa", "city": "Gdańsk", "lat": 54.380139, "lon": 18.619766},
            "PdBialAlPils": {"name": "Białystok, al. Piłsudskiego", "city": "Białystok", "lat": 53.1320, "lon": 23.1580},
            "PdBialPPiech": {"name": "Białystok, ul. Piasta/Piechowskiego", "city": "Białystok", "lat": 53.1350, "lon": 23.1750},
            # Missing coordinates anomalies for WSSE/WIOŚ stations (Silesian, Greater Poland, Lesser Poland, etc.)
            "PkRzeszWIOSLang": {"name": "Rzeszów, ul. Langiewicza (WSSE/WIOŚ)", "city": "Rzeszów", "lat": 50.0381,
                                "lon": 21.9961},
            "SlBedziBedz_kosci": {"name": "Będzin_kosci-WSSE", "city": "Będzin", "lat": 50.3249, "lon": 19.1235},
            "SlBielbBiel_broni": {"name": "BielskoB_broniew-WSSE", "city": "Bielsko-Biała", "lat": 49.8223,
                                  "lon": 19.0435},
            "SlBielbBiel_langi": {"name": "BielskoB_langiew-WIOŚ", "city": "Bielsko-Biała", "lat": 49.8000,
                                  "lon": 19.0450},
            "SlCieszCies_rynek": {"name": "Cieszyn_rynek-WSSE", "city": "Cieszyn", "lat": 49.7513, "lon": 18.6322},
            "SlCzestCzes_biega": {"name": "Częstochowa_biegan-WSSE", "city": "Częstochowa", "lat": 50.8118,
                                  "lon": 19.1203},
            "SlDabro1000L": {"name": "Dąbrowa Górnicza, ul. Tysiąclecia", "city": "Dąbrowa Górnicza", "lat": 50.3291,
                             "lon": 19.2312},
            "SlDabroDabr_1000L": {"name": "Dąbrowa Górnicza, ul. Tysiąclecia", "city": "Dąbrowa Górnicza",
                                  "lat": 50.3291, "lon": 19.2312},
            "SlDabroDabr_ziolo": {"name": "Dąbrowa Górnicza, Zioł-WIOŚ", "city": "Dąbrowa Górnicza", "lat": 50.3200,
                                  "lon": 19.1880},
            "SlGliwiGliw_kujaw": {"name": "Gliwice_kujaw-WIOŚ/WSSE", "city": "Gliwice", "lat": 50.2884, "lon": 18.6677},
            "SlKlobuKlob_zamko": {"name": "Kłobuck_zamkowa-WSSE", "city": "Kłobuck", "lat": 50.9038, "lon": 18.9405},
            "SlLubliLubl_dworc": {"name": "Lubliniec_dworcowa-WSSE", "city": "Lubliniec", "lat": 50.6720,
                                  "lon": 18.6830},
            "SlMyszkMysz_straz": {"name": "Myszków_strazacka-WSSE", "city": "Myszków", "lat": 50.5735, "lon": 19.3243},
            "SlRacibRaci_towar": {"name": "Racibórz_towarzy-WSSE", "city": "Racibórz", "lat": 50.0910, "lon": 18.2120},
            "SlRybniRybn_janie": {"name": "Rybnik_janie-WSSE", "city": "Rybnik", "lat": 50.0988, "lon": 18.5441},
            "SlWojkoBedz_pader": {"name": "Wojkowice_pader-WIOŚ", "city": "Wojkowice", "lat": 50.3621, "lon": 19.0195},
            "SlZabrzZabr_wolno": {"name": "Zabrze_wolno-WIOS", "city": "Zabrze", "lat": 50.3113, "lon": 18.7844},
            "SlZawieZawi_listo": {"name": "Zawiercie-11listop-WSSE", "city": "Zawiercie", "lat": 50.4900,
                                  "lon": 19.4285},
            "SlZywieZywi_krasi": {"name": "Żywiec_krasin-WSSE", "city": "Żywiec", "lat": 49.6890, "lon": 19.2001},
            "WpChodziez57196": {"name": "Chodzież ul. Reymonta 12", "city": "Chodzież", "lat": 52.9934, "lon": 16.9168},
            "WpGniezno63302": {"name": "Gniezno, ul. Jana Pawła II 2", "city": "Gniezno", "lat": 52.5312,
                               "lon": 17.6045},
            "WpGostyn41153": {"name": "Gostyń, ul. K. Marcinkowskiego 8/9", "city": "Gostyń", "lat": 51.8795,
                              "lon": 17.0142},
            "WpJarocin25218": {"name": "Jarocin, ul. Wąska 2", "city": "Jarocin", "lat": 51.9702, "lon": 17.5029},
            "WpKalisz25001": {"name": "Kalisz, ul. Serbinowska 5", "city": "Kalisz", "lat": 51.7584, "lon": 18.1062},
            "WpKalisz25002": {"name": "Kalisz, ul. Nowy Świat 2a", "city": "Kalisz", "lat": 51.7645, "lon": 18.0934},
            "WpKaliszRynek251010": {"name": "Kalisz, Rynek Główny", "city": "Kalisz", "lat": 51.7635, "lon": 18.0911},
            "WpKolo31186": {"name": "Koło, ul. Sportowa", "city": "Koło", "lat": 52.2012, "lon": 18.6364},
            "WpKonin31017": {"name": "Konin, ul. Wieniawskiego 8", "city": "Konin", "lat": 52.2355, "lon": 18.2570},
            "WpKonin31018": {"name": "Konin, ul. Leśna 23", "city": "Konin", "lat": 52.2155, "lon": 18.2700},
            "WpKoninStaszica": {"name": "Konin, ul. Staszica 16", "city": "Konin", "lat": 52.2140, "lon": 18.2612},
            "WpKoscian41251": {"name": "Kościan, ul. Piaskowa 42a", "city": "Kościan", "lat": 52.0831, "lon": 16.6582},
            "WpKrotoszyn25315": {"name": "Krotoszyn, ul. Floriańska 10", "city": "Krotoszyn", "lat": 51.6961,
                                 "lon": 17.4361},
            "WpLeszno41501": {"name": "Leszno, ul. Krótka 5", "city": "Leszno", "lat": 51.8398, "lon": 16.5778},
            "WpLubon63217": {"name": "Luboń, ul. Powstańców Wlkp 42", "city": "Luboń", "lat": 52.3392, "lon": 16.8925},
            "WpOborniki63": {"name": "Oborniki", "city": "Oborniki", "lat": 52.6465, "lon": 16.8155},
            "WpOdolanow": {"name": "Odolanów", "city": "Odolanów", "lat": 51.5723, "lon": 17.6775},
            "WpOstrowWlkp.25103": {"name": "Ostrów Wlkp., ul. Rowińskiego 3", "city": "Ostrów Wielkopolski",
                                   "lat": 51.6441, "lon": 17.8091},
            "WpPila57192": {"name": "Piła, ul. Okrzei 8", "city": "Piła", "lat": 53.1558, "lon": 16.7460},
            "WpPoznan63003": {"name": "Poznań, ul. Rycerska 10", "city": "Poznań", "lat": 52.3995, "lon": 16.8580},
            "WpPoznan63043": {"name": "Poznań, ul. Polna 33", "city": "Poznań", "lat": 52.4131, "lon": 16.8992},
            "WpPoznan63047": {"name": "Poznań, os. Armii Krajowej 100", "city": "Poznań", "lat": 52.3853,
                              "lon": 16.9458},
            "WpPoznan63097": {"name": "Poznań, ul. Kościuszki 118", "city": "Poznań", "lat": 52.4068, "lon": 16.9200},
            "WpPoznan63099": {"name": "Poznań, ul. Słowiańska 78", "city": "Poznań", "lat": 52.4283, "lon": 16.9234},
            "WpPoznan63123": {"name": "Poznań, ul. Chłapowskiego 12", "city": "Poznań", "lat": 52.3942, "lon": 16.9100},
            "WpRawicz41303": {"name": "Rawicz, Wały Dąbrowskiego 2", "city": "Rawicz", "lat": 51.6111, "lon": 16.8625},
            "WpSwarzedz": {"name": "Swarzędz, ul. Mielżyńskiego 1", "city": "Swarzędz", "lat": 52.4023, "lon": 17.0754},
            "WpSzamotuly63602": {"name": "Szamotuły, ul. Dworcowa 28", "city": "Szamotuły", "lat": 52.6105,
                                 "lon": 16.5818},
            "WpTurek31046": {"name": "Turek, ul. Uniejowska 1a", "city": "Turek", "lat": 52.0125, "lon": 18.5032},
            "WpWagrowiec57203": {"name": "Wągrowiec, ul. Krótka 4", "city": "Wągrowiec", "lat": 52.8123,
                                 "lon": 17.1994},
            "WpWrzesnia63346": {"name": "Września, ul. Legii Wrzesińskiej 22", "city": "Września", "lat": 52.3278,
                                "lon": 17.5855},
            "LdBrzeziWSSEMReforma": {"name": "Brzeziny-Reformacka", "city": "Brzeziny", "lat": 51.7971, "lon": 19.7431},
            "LdWielunWSSEMWojskaP": {"name": "Wieluń-WojskaPolskiego", "city": "Wieluń", "lat": 51.2219,
                                     "lon": 18.5714},
            "MpKrynicWSSENowo1002": {"name": "Krynica Nowotarskiego RWM", "city": "Krynica-Zdrój", "lat": 49.4172,
                                     "lon": 20.9578},
            "MpKrzeszWIOSKulc0605": {"name": "Krzeszowice Plac Kulczyńskiego", "city": "Krzeszowice", "lat": 50.1347,
                                     "lon": 19.6322},
            "MpMyslenWIOSKazi0901": {"name": "Myslenice Kazimierza Wielkiego", "city": "Myślenice", "lat": 49.8322,
                                     "lon": 19.9383},
            "MpRabkaWSSEOrka1105": {"name": "Rabka Orkana", "city": "Rabka-Zdrój", "lat": 49.6108, "lon": 19.9678},
            "MpSuchaWIOSBeni1501": {"name": "Sucha Beskidzka Beniowskiego", "city": "Sucha Beskidzka", "lat": 49.7411,
                                    "lon": 19.5936},
            "MpSzarowWIOS1901": {"name": "Szarów1901", "city": "Szarów", "lat": 50.0075, "lon": 20.2592},
            "MpWolbroWIOSFabr1204": {"name": "Wolbrom Fabryczna", "city": "Wolbrom", "lat": 50.3805, "lon": 19.7561},
        }

        # Translation dictionary for common abbreviations found in historical station codes
        self.city_aliases = {
            "wlocl": "Włocławek", "warsz": "Warszawa", "war": "Warszawa", "krakow": "Kraków", "krak": "Kraków",
            "wroc": "Wrocław", "bydg": "Bydgoszcz", "czest": "Częstochowa", "czesto": "Częstochowa",
            "katow": "Katowice", "kato": "Katowice",
            "tar": "Tarnów", "nsacz": "Nowy Sącz", "piotrk": "Piotrków Trybunalski", "pio": "Piotrków Trybunalski",
            "radoms": "Radomsko", "rad": "Radom", "torun": "Toruń", "toru": "Toruń", "sosno": "Sosnowiec",
            "gliwi": "Gliwice", "zabrz": "Zabrze", "zab": "Zabrze",
            "szcz": "Szczecin", "szczec": "Szczecin", "pozn": "Poznań", "bialy": "Białystok", "bia": "Białystok",
            "gda": "Gdańsk", "gdy": "Gdynia", "sop": "Sopot", "lub": "Lublin", "lublin": "Lublin", "pola": "Połaniec",
            "kiel": "Kielce", "czer": "Czerniawa", "leg": "Legnica", "zgorz": "Zgorzelec", "walb": "Wałbrzych",
            "walbrz": "Wałbrzych",
            "jel": "Jelenia Góra", "jelgor": "Jelenia Góra", "ols": "Olsztyn", "olszty": "Olsztyn", "suw": "Suwałki",
            "lom": "Łomża", "lomza": "Łomża", "rzesz": "Rzeszów", "jaslo": "Jasło", "przem": "Przemyśl",
            "kros": "Krosno",
            "tcze": "Tczew", "leb": "Lębork", "mal": "Malbork", "slup": "Słupsk", "kosz": "Koszalin", "kos": "Koszalin",
            "pila": "Piła", "koni": "Konin", "kalisz": "Kalisz", "kali": "Kalisz", "ziel": "Zielona Góra",
            "zary": "Żary",
            "gorz": "Gorzów Wielkopolski", "gorzow": "Gorzów Wielkopolski", "lodz": "Łódź", "pabi": "Pabianice",
            "zgie": "Zgierz",
            "kutn": "Kutno", "lask": "Łask", "biel": "Bielsko-Biała", "cies": "Cieszyn",
            "ciesz": "Cieszyn",
            "dabro": "Dąbrowa Górnicza", "tychy": "Tychy", "wodz": "Wodzisław Śląski",
            "wodzi": "Wodzisław Śląski",
            "zywie": "Żywiec", "opole": "Opole", "kkozle": "Kędzierzyn-Koźle", "zdze": "Zdzieszowice",
            "zdziel": "Zdzieszowice", "zdzie": "Zdzieszowice",
            "ploc": "Płock", "plock": "Płock", "sied": "Siedlce", "siedlce": "Siedlce", "zyra": "Żyrardów",
            "zyrard": "Żyrardów",
            "bielsk": "Bielsk Podlaski", "hajnowk": "Hajnówka", "augusto": "Augustów", "dzier": "Dzierżoniów",
            "olaw": "Oława", "olawa": "Oława",
            "piast": "Piastów", "otwo": "Otwock", "skaw": "Skawina", "trzebi": "Trzebinia", "zakopa": "Zakopane",
            "nowi": "Nowiny",
            "chodziez": "Chodzież", "gostyn": "Gostyń", "jarocin": "Jarocin", "kolo": "Koło",
            "koscian": "Kościan", "krotoszyn": "Krotoszyn", "leszno": "Leszno", "lubon": "Luboń",
            "oborniki": "Oborniki", "odolanow": "Odolanów", "ostrowwlkp": "Ostrów Wielkopolski",
            "poznan": "Poznań", "rawicz": "Rawicz", "swarzedz": "Swarzędz", "szamotuly": "Szamotuły",
            "turek": "Turek", "wagrowiec": "Wągrowiec", "wrzesnia": "Września", "gniezno": "Gniezno",

            "bedzi": "Będzin", "bielb": "Bielsko-Biała", "klobu": "Kłobuck", "lubli": "Lubliniec",
            "myszk": "Myszków", "racib": "Racibórz", "rybni": "Rybnik", "zawie": "Zawiercie"
        }

    def load_master_metadata(self):
        """
        Reads the official station metadata Excel file and populates the internal registry.
        Creates a normalized version of each station code for easier mapping later.
        """
        if not self.metadata_path.exists():
            return

        df = pd.read_excel(self.metadata_path, dtype=str)
        # Clean column names by removing trailing spaces and newlines
        df.columns = [str(c).replace('\n', ' ').strip() for c in df.columns]

        # Identify the column containing the old/historic station code
        old_col = next((c for c in df.columns if 'Stary Kod stacji' in c), None)

        for _, row in df.iterrows():
            code = str(row.get('Kod stacji', '')).strip()
            old_code = str(row.get(old_col, '')) if old_col else ''

            s_name = str(row.get('Nazwa stacji', '')).strip() if pd.notna(row.get('Nazwa stacji')) else None
            s_city = str(row.get('Miejscowość', '')).strip() if pd.notna(row.get('Miejscowość')) else None

            # Extract city from name if missing
            if not s_city and s_name and "," in s_name:
                s_city = s_name.split(",")[0].strip()

            info = {
                "name": s_name,
                "city": s_city,
                "lat": self._parse_float(row.get('WGS84 φ N')),
                "lon": self._parse_float(row.get('WGS84 λ E'))
            }

            # Map the parsed information to both the current and historic code
            for c in [code, old_code]:
                if c and c.lower() != 'nan':
                    self.registry[c] = info
                    self.normalized_registry[self._clean(c)] = info

    def resolve_station_info(self, raw_code: str) -> Dict[str, Any]:
        """
        Attempts to find a matching metadata entry for a raw station code.
        The matching is done in multiple priority-based steps.

        Args:
            raw_code (str): The uncleaned station code extracted from an Excel header.

        Returns:
            Dict[str, Any]: A dictionary containing name, city, lat, and lon.
        """
        # Step 1: Check hardcoded exceptions for missing coordinates
        if raw_code in self.armaag_exceptions:
            return self.armaag_exceptions[raw_code].copy()

        # Step 2: Check for an exact match in the official registry
        if raw_code in self.registry:
            return self.registry[raw_code].copy()

        # Extract the core code (usually skipping the 2-letter voivodeship prefix)
        core_code = raw_code[2:].lower() if len(raw_code) > 4 else raw_code.lower()

        # Step 3: Remove technical suffixes (only at word boundaries to avoid truncating city names)
        core_code = re.sub(r'[_]?(wios|mob|imgw|pan|do|co|opsis|a[a-z]*_)\b', '', core_code)

        # Step 4: Expand known city aliases
        for alias, full_name in self.city_aliases.items():
            if core_code.startswith(alias):
                core_code = core_code.replace(alias, full_name, 1)
                break

        clean_target = self._clean(core_code)

        # Step 5: Check normalized exact match
        if clean_target in self.normalized_registry:
            return self.normalized_registry[clean_target].copy()

        # Step 6: Ignore leading zeros in the registry keys
        stripped = clean_target.replace("0", "")
        if len(stripped) > 4:
            for key, info in self.normalized_registry.items():
                if stripped in key.replace("0", ""):
                    return info.copy()

        # Step 7: Final attempt using SequenceMatcher (fuzzy matching)
        best_ratio = 0
        best_info = None
        for key, info in self.normalized_registry.items():
            ratio = difflib.SequenceMatcher(None, clean_target, key).ratio()
            if ratio > 0.55:
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_info = info

        if best_info:
            return best_info.copy()

        # Return a fallback empty schema if completely unmatched
        return {"name": None, "city": None, "lat": None, "lon": None}

    def _clean(self, val: str) -> str:
        """
        Normalizes a string by converting it to lowercase, removing accents,
        and stripping all non-alphanumeric characters.
        """
        import unicodedata
        text = unicodedata.normalize('NFKD', str(val)).encode('ASCII', 'ignore').decode('utf-8').lower()
        return re.sub(r'[^a-z0-9]', '', text)

    def _parse_float(self, val: Any) -> Optional[float]:
        """
        Safely attempts to cast a value to float, ensuring it falls within
        the geographical bounds of Poland.
        """
        try:
            f = float(val)
            return f if 13.0 < f < 56.0 else None
        except (ValueError, TypeError):
            return None
