from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from .database import Base


class Station(Base):
    """
    Represents an environmental monitoring station.
    """
    __tablename__ = "stations"

    # station_code is the primary key (e.g., 'DsCzer02')
    station_code = Column(String, primary_key=True, index=True)
    city = Column(String, nullable=False)
    latitude = Column(Numeric(precision=9, scale=6), nullable=True)
    longitude = Column(Numeric(precision=9, scale=6), nullable=True)

    # Relationships
    pollution_levels = relationship("PollutionLevel", back_populates="station")
    observations = relationship("Observation", back_populates="station")


class PollutionLevel(Base):
    """
    Represents air pollution measurement at a specific time and station.
    """
    __tablename__ = "pollution_levels"

    id = Column(Integer, primary_key=True, index=True)
    parameter = Column(String, nullable=False)  # e.g., 'NO2', 'NOx'
    value = Column(Numeric(precision=10, scale=2), nullable=False)
    timestamp = Column(DateTime, nullable=False)

    station_code = Column(String, ForeignKey("stations.station_code"), nullable=False)

    # Relationships
    station = relationship("Station", back_populates="pollution_levels")


class Bird(Base):
    """
    Represents a bird species (e.g., from GBIF taxonomy).
    """
    __tablename__ = "birds"

    id = Column(Integer, primary_key=True, index=True)  # GBIF TaxonKey
    species_name = Column(String, nullable=False)  # Scientific or common name

    # Relationships
    observations = relationship("Observation", back_populates="bird")


class Observation(Base):
    """
    Represents a bird observation occurrence near a monitoring station.
    """
    __tablename__ = "observations"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False)
    search_radius = Column(Float, nullable=False)  # Radius in km used for search

    # Coordinates where the bird was actually seen
    latitude = Column(Numeric(precision=9, scale=6), nullable=True)
    longitude = Column(Numeric(precision=9, scale=6), nullable=True)

    bird_id = Column(Integer, ForeignKey("birds.id"), nullable=False)
    station_code = Column(String, ForeignKey("stations.station_code"), nullable=False)

    # Relationships
    bird = relationship("Bird", back_populates="observations")
    station = relationship("Station", back_populates="observations")