import os
import time
import requests
from dotenv import load_dotenv

def get_usage_keys(species_list):
    """Fetch GBIF usage keys for a list of species names."""
    url = 'https://api.gbif.org/v1/species/match?name='
    usage_keys = []
    print("Finding usage keys...")
    for species in species_list:
        response = requests.get(f"{url}{species}")
        response.raise_for_status()
        data = response.json()
        usage_key = data.get("usageKey")
        if not usage_key:
            raise Exception(f"Could not find usage key for {species}")
        usage_keys.append(usage_key)
        print(f"  - {species}: {usage_key}")
    return usage_keys

def request_download(user, password, email, usage_keys):
    """Submit a download request to GBIF."""
    print("\nRequesting download...")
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

    response = requests.post(
        "https://api.gbif.org/v1/occurrence/download/request",
        json=body,
        auth=(user, password)
    )
    response.raise_for_status()
    download_key = response.text
    print(f"Download requested. Key: {download_key}")
    return download_key

def wait_for_download(download_key):
    """Poll GBIF API until the download is ready."""
    status_url = f"https://api.gbif.org/v1/occurrence/download/{download_key}"
    print("Waiting for download to be ready (this may take several minutes)...")

    while True:
        status_response = requests.get(status_url)
        status_response.raise_for_status()
        status_data = status_response.json()
        status = status_data.get("status")
        
        print(f"  Status: {status}")
        
        if status == 'SUCCEEDED':
            return status_data.get("downloadLink")
        elif status in ['FAILED', 'KILLED', 'CANCELLED']:
            raise Exception(f"Download failed with status: {status}")
        
        time.sleep(30)

def download_file(download_link, download_key):
    """Download the resulting ZIP file."""
    print(f"\nDownloading file from {download_link}...")
    file_name = f"{download_key}.zip"
    with requests.get(download_link, stream=True) as r:
        r.raise_for_status()
        with open(file_name, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    print(f"Download complete: {file_name}")
    return file_name

def main():
    load_dotenv()

    GBIF_USER = os.getenv('GBIF_USER')
    GBIF_PWD = os.getenv('GBIF_PWD')
    GBIF_EMAIL = os.getenv('GBIF_EMAIL')

    # List of selected urban bird species for air pollution analysis
    species_list = [
        "Passer domesticus",  # Wróbel zwyczajny
        "Cyanistes caeruleus",  # Sikora modraszka
        "Apus apus",  # Jerzyk zwyczajny
        "Parus major",  # Bogatka zwyczajna
        "Columba livia f. urbana",  # Gołąb miejski
        "Corvus frugilegus",  # Gawron
        "Pica pica",  # Sroka
        "Turdus merula",  # Kos
        "Sitta europaea",  # Kowailk
        "Sturnus vulgaris",  # Szpak
        "Cyanistes caeruleus",  # Modraszka
        "Columba palumbus"  # Grzywacz
    ]


    if not all([GBIF_USER, GBIF_PWD, GBIF_EMAIL]):
        print("Error: GBIF_USER, GBIF_PWD, and GBIF_EMAIL must be set in .env or environment.")
        return
    
    try:
        usage_keys = get_usage_keys(species_list)
        download_key = request_download(GBIF_USER, GBIF_PWD, GBIF_EMAIL, usage_keys)
        download_link = wait_for_download(download_key)
        download_file(download_link, download_key)
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
