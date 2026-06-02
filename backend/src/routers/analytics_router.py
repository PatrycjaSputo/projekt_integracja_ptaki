from typing import List
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from src import schemas, crud, auth, models, cache
from src.database import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/options", response_model=schemas.AnalyticsOptionsResponse)
def read_analytics_options(db: Session = Depends(get_db)):
    """
    Returns the list of available cities, years, and species names
    to populate filters in the frontend dashboard.
    Uses a pre-calculated global cache for instant response times.
    """
    return cache.get_cached_options(db)


@router.get("/cities", response_model=List[str])
def get_top_cities_list(
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns the top 10 largest cities in Poland that exist in the database."""
    return crud.get_top_cities(db)


@router.get("/weekly-report", response_model=schemas.MapDataResponse)
def get_weekly_station_report(
        year: int = Query(..., description="The year to retrieve data for"),
        week: int = Query(..., description="The week number (1-53)"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns detailed bird observations and NO2 data for all stations for a specific week."""
    report = crud.get_weekly_station_report(db, year=year, week=week)
    return report


@router.get("/weekly-trends", response_model=List[schemas.WeeklyTrendResponse])
def read_weekly_trends(
        city: str = Query(..., description="Filter by city name"),
        year: int = Query(..., description="Filter by specific year"),
        birds: List[str] = Query(..., description="List of species names"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """
    Returns the weekly trends showing how bird indicator species correlate
    with the average NO2 exposure levels for a specific city and year.
    Ensures data for all 52 weeks is returned, even if sightings are zero.
    """
    trends = crud.get_weekly_trends(db, year=year, species_names=birds, city=city)

    if not trends:
        raise HTTPException(status_code=404, detail="No trends data found for the selected criteria.")
    return trends

@router.get("/correlation", response_model=List[schemas.CorrelationPointResponse])
def get_correlation_data(
        city: str = Query(..., description="Filter by city name"),
        year: int = Query(..., description="Filter by specific year"),
        month: int = Query(None, description="Optional filter by month"),
        birds: str = Query(None, alias="species", description="Species name"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """
    Returns correlation data points (NO2 vs sightings) for a city, year, and optional month/species.
    """
    points = crud.get_correlation_data(db, city=city, species=birds, year=year, month=month)
    return points

@router.get("/{station_code}")
def get_integrated_analytics(
        station_code: str,
        parameter: str = "NO2",
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Returns high-level statistics for a station."""
    result = crud.get_station_analytics(db, station_code=station_code, param=parameter)
    if result["pollution_records"] == 0:
        raise HTTPException(status_code=404, detail="No data found for this station")
    return result

# XML export


@router.get("/export/xml")
def export_trends_to_xml(
        city: str = Query(None, description="Filter by city"),
        year: int = Query(None, description="Filter year"),
        birds: List[str] = Query(None, description="List of species names"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.require_admin)
):
    """
    Fetches the same data as /weekly-trends but returns it formatted as an XML file.
    """
    # 1. Fetch the exact same data as the JSON endpoint
    trends = crud.get_weekly_trends(db, year=year, species_names=birds, city=city)

    if not trends:
        raise HTTPException(status_code=404, detail="No trends data found to export.")

    # 2. Build the XML Tree
    root = Element("EcoBirdsAnalytics")

    # Metadata section
    meta = SubElement(root, "Metadata")
    SubElement(meta, "GeneratedBy").text = current_user.username
    SubElement(meta, "RecordCount").text = str(len(trends))

    # Data section
    records = SubElement(root, "Records")

    for row in trends:
        record = SubElement(records, "TrendRecord")

        # Trends is a list of dictionaries (from crud.py)
        SubElement(record, "SpeciesName").text = str(row.get("species_name", ""))
        SubElement(record, "CommonNamePL").text = str(row.get("common_name_pl", ""))
        SubElement(record, "City").text = str(row.get("city", ""))
        SubElement(record, "Year").text = str(row.get("year", ""))
        SubElement(record, "WeekNumber").text = str(row.get("week_number", ""))
        SubElement(record, "Season").text = str(row.get("season", ""))
        SubElement(record, "SightingsCount").text = str(row.get("sightings_count", 0))
        SubElement(record, "AvgNO2Exposure").text = str(row.get("avg_no2_exposure", 0.0))

    # 3. Pretty-print the XML (adds indents and newlines)
    raw_xml = tostring(root, 'utf-8')
    parsed_xml = minidom.parseString(raw_xml)
    pretty_xml = parsed_xml.toprettyxml(indent="    ")

    # 4. Return as a downloadable file
    file_name = f"birds_pollution_export_{year}.xml"

    return Response(
        content=pretty_xml,
        media_type="application/xml",
        headers={"Content-Disposition": f"attachment; filename={file_name}"}
    )
