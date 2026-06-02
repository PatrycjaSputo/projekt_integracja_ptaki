# projekt_integracja_ptaki
Projekt zaliczeniowy na przedmiot Integracja Systemów. Wpływ zanieczyszczenia powietrza spalinami samochodowymi na występowanie ptaków miejskich w Polsce.

## Skład grupy projektowej i podział ról

Patrycja Sputo, Szymon Kowalik

Patrycja Sputo: 
* przygotowanie danych o zanieczyszczeniach powietrza
* architektura backendu
* projekt i wdrożenie bazy danych PostgreSQL
* autoryzacja JWT
* logika importu danych, mapowanie przestrzenne
* API (FastAPI)
* dodanie autoryzacji po stronie backendu

Szymon Kowalik:
* przygotowanie danych o występowaniach ptaków
* frontend i wizualizacja danych
* logowanie po stronie frontendu
* docker compose
* endpoint danych dziennych

Folder `backend` zawiera kod serwerowy projektu Eco Birds. 

## Technologie
### Backend
- **Serwer backend:** Python 3.14
- **Framework API:** FastAPI
- **Baza danych (ORM):** SQLAlchemy
- **Silnik bazy danych:** PostgreSQL
- **Menedżer pakietów:** uv

### Frontend
- **React**
- **Vite**

### Infrastruktura
- **Docker**

## Uruchomienie przy użyciu Docker
Wymagane jest wcześniejsze uzupełnienie zmiennych środowiskowych oraz dodanie właściwego pliku z obserwacjami ptaków (birds.csv) do folderu backend/data/birds.

Aby zbudować i uruchomić kontenery w tle, wykonaj polecenie w głównym katalogu projektu:
```bash
docker compose up -d --build
```
*Aplikacja API będzie dostępna pod adresem: `http://localhost:8000/docs`*

Aby zatrzymać działanie kontenerów:
```bash
docker compose down
```
## Dokumentacja API
Po uruchomieniu serwera, automatycznie generowana jest interaktywna dokumentacja Swagger.
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Struktura Projektu
- `/src` - Główna logika API (Modele bazy danych, Schematy Pydantic, operacje CRUD, Endpointy).
- `/scripts` - Narzędzia pomocnicze do importu danych i analizy przestrzennej (Spatial Join).
- `/data` - Surowe pliki JSON, Excel oraz CSV (ignorowane przez system Git).
