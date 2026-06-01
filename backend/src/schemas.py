from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional, List

# ==========================================
# BIRD SCHEMAS
# ==========================================

class BirdBase(BaseModel):
    id: int  # GBIF TaxonKey
    species_name: str

class BirdCreate(BirdBase):
    pass

class BirdResponse(BirdBase):
    class Config:
        from_attributes = True


# ==========================================
# POLLUTION LEVEL SCHEMAS
# ==========================================

class PollutionLevelBase(BaseModel):
    parameter: str  # e.g., 'NO2', 'NOx'
    value: float
    timestamp: datetime
    station_code: str

class PollutionLevelCreate(PollutionLevelBase):
    pass

class PollutionLevelResponse(PollutionLevelBase):
    id: int

    class Config:
        from_attributes = True


# ==========================================
# OBSERVATION SCHEMAS
# ==========================================

class ObservationBase(BaseModel):
    timestamp: datetime
    search_radius: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    bird_id: int
    station_code: str

class ObservationCreate(ObservationBase):
    pass

class ObservationResponse(ObservationBase):
    id: int

    class Config:
        from_attributes = True


# ==========================================
# RAW BIRD OCCURRENCE SCHEMAS (GBIF)
# ==========================================

class BirdOccurrenceBase(BaseModel):
    gbif_id: int
    bird_id: int
    latitude: float
    longitude: float
    observation_date: date

class BirdOccurrenceCreate(BirdOccurrenceBase):
    pass

class BirdOccurrenceResponse(BirdOccurrenceBase):
    id: int

    class Config:
        from_attributes = True


# ==========================================
# STATION SCHEMAS
# ==========================================

class StationBase(BaseModel):
    station_code: str
    city: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class StationCreate(StationBase):
    pass

class StationResponse(StationBase):
    # Optional: You can include nested data in responses
    # pollution_levels: List[PollutionLevelResponse] = []
    # observations: List[ObservationResponse] = []

    class Config:
        from_attributes = True

class LocationResponse(BaseModel):
    station_code: str
    city: str

    class Config:
        from_attributes = True


class WeeklyTrendResponse(BaseModel):
    species_name: str
    station_code: str
    city: str
    year: int
    week_number: int
    season: str
    sightings_count: int
    avg_no2_exposure: float

    class Config:
        from_attributes = True