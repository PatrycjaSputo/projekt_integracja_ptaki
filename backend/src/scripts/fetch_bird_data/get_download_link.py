import os
import requests
from dotenv import load_dotenv

# Modular imports
from src import config

def get_usage_keys(species_list):
    """Fetch GBIF usage keys for a list of species names."""
    url = 'https://api.gbif.org/v1/species/match?name='
    usage_keys = []
    print("Finding usage keys...")
    for species in species_list:
        try:
            response = requests.get(f"{url}{species}")
            response.raise_for_status()
            data = response.json()
            usage_key = data.get("usageKey")
            if usage_key:
                usage_keys.append(usage_key)
                print(f"  - {species}: {usage_key}")
            else:
                print(f"  [Warning] Could not find usage key for {species}")
        except Exception as e:
            print(f"  [Error] Failed to fetch key for {species}: {e}")
    return usage_keys

def request_download(user, password, email, usage_keys):
    """Submit a download request to GBIF."""
    print(f"\nRequesting download for {len(usage_keys)} species...")
    body = {
        "creator": user,
        "notificationAddresses": [email],
        "sendNotification": True,
        "format": "SIMPLE_CSV",
        "predicate": {
            "type": "and",
            "predicates": [
                {"type": "equals", "key": "COUNTRY", "value": "PL"},
                {"type": "in", "key": "TAXON_KEY", "values": usage_keys},
                {"type": "greaterThanOrEquals", "key": "YEAR", "value": "2000"},
                {"type": "lessThanOrEquals", "key": "YEAR", "value": "2025"}
            ]
        }
    }

    try:
        response = requests.post(
            "https://api.gbif.org/v1/occurrence/download/request",
            json=body,
            auth=(user, password)
        )
        response.raise_for_status()
        download_key = response.text
        print(f"Successfully requested download with key: {download_key}")
        return download_key
    except Exception as e:
        print(f"  [Error] GBIF Request failed: {e}")
        return None

def main():
    load_dotenv(config.PROJECT_ROOT / ".env")

    GBIF_USER = os.getenv('GBIF_USER')
    GBIF_PWD = os.getenv('GBIF_PWD')
    GBIF_EMAIL = os.getenv('GBIF_EMAIL')

    if not all([GBIF_USER, GBIF_PWD, GBIF_EMAIL]):
        print("Error: GBIF credentials (USER, PWD, EMAIL) not found in .env")
        return

    # List of selected urban bird species
    species_list = [
        "Passer domesticus", "Cyanistes caeruleus", "Apus apus",
        "Parus major", "Columba livia", "Corvus frugilegus",
        "Pica pica", "Turdus merula", "Sitta europaea",
        "Sturnus vulgaris", "Columba palumbus"
    ]
    
    usage_keys = get_usage_keys(species_list)
    if usage_keys:
        request_download(GBIF_USER, GBIF_PWD, GBIF_EMAIL, usage_keys)

if __name__ == "__main__":
    main()
