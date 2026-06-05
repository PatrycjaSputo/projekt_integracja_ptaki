# projekt_integracja_ptaki
Projekt zaliczeniowy na przedmiot Integracja Systemów. Wpływ zanieczyszczenia powietrza spalinami samochodowymi na występowanie ptaków miejskich w Polsce.

## Opis projektu

Celem projektu jest połączenie historycznych rekordów z pomiarami jakości powietrza (GIOŚ) z oddolnymi obserwacjami biologicznymi (GBIF). Projekt analizuje wpływ zanieczyszczeń powietrza gazami takimi jak NO2 na występowania ptaków w miastach. 
Pod uwagę wzięto ptaki powszechnie występujące w Polsce takie jak: sroka, gawron, wróbel, gołąb itp. Obserwacje ptaków były łączone z najbliższą stacją w odległości nie większej niż 3 km.

## Pytania, na które można znaleźć odpowiedzi, wykorzystując przygotowaną aplikację

* Czy stężenie spalin ma faktyczny wpływ na występowanie ptaków w Polsce?
* Jakie polskie miasta mają najwięcej zanieczyszczeń?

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
* usprawnienie importu danych

## Źródła danych

* Dane o zanieczyszczeniach: https://powietrze.gios.gov.pl/pjp/archives
* Dane o obserwacjach ptaków: https://www.gbif.org/occurrence/download/0030982-260519110011954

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
- **MUI**
- **Mapa:** leaflet
- **Wykresy:** Recharts

### Infrastruktura
- **Docker**

## Uruchomienie przy użyciu Docker
**Wymagane jest wcześniejsze uzupełnienie zmiennych środowiskowych (.env) oraz dodanie właściwego pliku z obserwacjami ptaków (birds.csv) do folderu backend/data/birds.**

Aby zbudować i uruchomić kontenery w tle, wykonaj polecenie w głównym katalogu projektu:
```bash
docker compose up -d --build
```
**Aplikacja API będzie dostępna pod adresem: http://localhost:8000/docs** Można się tam zalogować użytkownikiem lub administratorem testowym, aby mieć dostęp do wszystkich enpointów. Rola administratora różwni się tym, że może pobierać wyeksportowane dane w formacie xml.

**Strona (frontend) będzie dostępna pod adresem http://localhost:5173/ i należy sie na niej zalogować użytkownikiem testowym lub administratorem testowym.** 

Aby zatrzymać działanie kontenerów:
```bash
docker compose down
```
## Dokumentacja API
Po uruchomieniu serwera, automatycznie generowana jest interaktywna dokumentacja Swagger.
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
