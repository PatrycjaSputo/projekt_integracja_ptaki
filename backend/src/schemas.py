"""
This module defines Pydantic schemas (Data Transfer Objects - DTOs).
These schemas serve two main purposes:
1. Validation: Guaranteeing that incoming requests contain correctly typed data.
2. Serialization: Shaping the outgoing API responses into clean JSON formats.
"""

from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional, List

# ==========================================
# AUTHENTICATION SCHEMAS
# ==========================================

class UserRoleBase(BaseModel):
    name: str

class UserRoleCreate(UserRoleBase):
    """Schema for creating a new user role."""
    pass

class UserRoleResponse(UserRoleBase):
    """Schema for returning user role data."""
    id: int

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    """Schema for registering a new user. Includes plaintext password for hashing."""
    username: str
    password: str
    role_id: int

class UserResponse(BaseModel):
    """Schema for returning user data. Intentionally OMITS the password for security."""
    id: int
    username: str
    role: UserRoleResponse # Nested representation of the user's role

    class Config:
        from_attributes = True

# ==========================================
# TOKEN SCHEMAS
# ==========================================

class Token(BaseModel):
    """Schema for the JWT token response returned upon successful login."""
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    """Schema representing the data payload embedded inside the JWT token."""
    username: Optional[str] = None


# ==========================================
# BIRD SCHEMAS
# ==========================================

class BirdBase(BaseModel):
    """Base fields representing a monitored bird species."""
    id: int  # Official GBIF TaxonKey identifier
    species_name: str  # e.g., 'Parus major', 'Columba livia'
    common_name_pl: Optional[str] = None

class BirdCreate(BirdBase):
    """Schema used when adding a new bird species via POST request."""
    pass

class BirdResponse(BirdBase):
    """Schema representing the structure of a bird species returned by the API."""
    class Config:
        # Allows Pydantic to read data automatically from SQLAlchemy Model objects
        from_attributes = True


# ==========================================
# POLLUTION LEVEL SCHEMAS
# ==========================================

class PollutionLevelBase(BaseModel):
    """Base fields for an air pollution reading."""
    parameter: str  # Pollutant type, e.g., 'NO2', 'NOx'
    value: float  # Measured concentration in µg/m³
    timestamp: datetime  # Exact date/time of the measurement
    station_code: str  # Foreign key linking to the monitoring station

class PollutionLevelCreate(PollutionLevelBase):
    """Schema used when uploading a new pollution reading."""
    pass

class PollutionLevelResponse(PollutionLevelBase):
    """Schema representing a pollution reading returned by the API."""
    id: int

    class Config:
        from_attributes = True


# ==========================================
# OBSERVATION SCHEMAS
# ==========================================

class ObservationBase(BaseModel):
    """
    Base fields for a spatially-joined observation.
    These represent bird occurrences mathematically linked to their nearest station.
    """
    timestamp: datetime
    search_radius: float  # The computed distance (or max allowed radius) in km
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    bird_id: int  # GBIF TaxonKey
    station_code: str  # The GIOŚ station this bird is linked to

class ObservationCreate(ObservationBase):
    """Schema used to manually create a linked observation."""
    pass

class ObservationResponse(ObservationBase):
    """Schema representing a joined observation returned by the API."""
    id: int

    class Config:
        from_attributes = True


# ==========================================
# RAW BIRD OCCURRENCE SCHEMAS (GBIF)
# ==========================================

class BirdOccurrenceBase(BaseModel):
    """
    Base fields for raw, unjoined bird sightings directly extracted from GBIF CSV files.
    """
    gbif_id: int  # Globally unique observation ID
    bird_id: int  # GBIF TaxonKey mapping to our 'birds' table
    latitude: float
    longitude: float
    observation_date: date  # Truncated date (YYYY-MM-DD)

class BirdOccurrenceCreate(BirdOccurrenceBase):
    """Schema used when uploading a raw bird occurrence."""
    pass

class BirdOccurrenceResponse(BirdOccurrenceBase):
    """Schema representing a raw bird occurrence returned by the API."""
    id: int  # Internal database ID

    class Config:
        from_attributes = True


# ==========================================
# STATION SCHEMAS
# ==========================================

class StationBase(BaseModel):
    """Base fields representing an air quality monitoring station."""
    station_code: str  # Unique GIOŚ identifier (e.g., 'DsCzer02')
    city: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class StationCreate(StationBase):
    """Schema used when registering a new monitoring station."""
    pass

class StationResponse(StationBase):
    """Schema representing a monitoring station returned by the API."""
    class Config:
        from_attributes = True


# ==========================================
# ANALYTICS & FRONTEND SCHEMAS
# ==========================================

class CorrelationPointResponse(BaseModel):
    station_code: str
    avg_no2: float
    sightings_count: int
    date_label: str

    class Config:
        from_attributes = True

class DailyTrendResponse(BaseModel):
    """
    Analytical schema for daily aggregated data.
    """
    species_name: str
    common_name_pl: Optional[str] = None
    city: str
    date: date
    sightings_count: int
    avg_no2_exposure: Optional[float]

    class Config:
        from_attributes = True


class WeeklyTrendResponse(BaseModel):
    """
    Analytical schema.
    Represents aggregated weekly data combining bird sightings with 
    peak (85th percentile) pollution exposure levels. Mapped directly from the SQL View.
    """
    species_name: str
    common_name_pl: Optional[str] = None
    city: str
    year: int
    week_number: int
    season: str  # e.g., 'Summer/Breeding', 'Winter/Heating'
    sightings_count: int  # Total number of birds seen in this exact week/location
    avg_no2_exposure: Optional[float]  # The aggregated peak (85th percentile) NO2 level for this week
    station_code: Optional[str] = None

    class Config:
        from_attributes = True


class AnalyticsOptionsResponse(BaseModel):
    """
    Available filter options for the analytics dashboard.
    """
    cities: list[str]
    years: list[int]
    species: list[str]

class LocationResponse(BaseModel):
    """
    Schema tailored for frontend dropdowns. 
    Provides a distinct list of locations that contain integrated analytic data.
    """
    station_code: str
    city: str

    class Config:
        from_attributes = True


class MapStationResponse(BaseModel):
    """
    Metadata for a station for a specific week on the map.
    """
    station_code: str
    city: str
    latitude: float
    longitude: float
    avg_no2: Optional[float]

    class Config:
        from_attributes = True

class MapObservationResponse(BaseModel):
    """
    Individual bird observation for a specific week on the map.
    """
    id: int
    latitude: float
    longitude: float
    common_name_pl: Optional[str] = None

    class Config:
        from_attributes = True

class MapDataResponse(BaseModel):
    """
    Combined map data separating stations and observations.
    """
    stations: List[MapStationResponse]
    observations: List[MapObservationResponse]
