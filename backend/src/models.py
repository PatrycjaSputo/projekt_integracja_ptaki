from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Float, Date, BigInteger
from sqlalchemy.orm import relationship
from .database import Base


# ==========================================
# AUTHENTICATION MODELS
# ==========================================

class UserRole(Base):
    """
    Represents a role that can be assigned to a user ('admin', 'user').
    Determines the level of access within the system.
    """
    __tablename__ = "user_roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)

    # Relationships
    users = relationship("User", back_populates="role")


class User(Base):
    """
    Represents a registered user in the system.
    Stores the securely hashed password, not the plaintext.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)

    role_id = Column(Integer, ForeignKey("user_roles.id"), nullable=False)

    # Relationships
    role = relationship("UserRole", back_populates="users")

# ==========================================
# DOMAIN MODELS (Birds & Pollution)
# ==========================================

class Station(Base):
    """
    Represents an environmental monitoring station.
    """
    __tablename__ = "stations"

    # station_code is the primary key (e.g., 'DsCzer02')
    station_code = Column(String, primary_key=True, index=True)
    city = Column(String, nullable=False)
    latitude = Column(Numeric(precision=9, scale=6), nullable=True, index=True)
    longitude = Column(Numeric(precision=9, scale=6), nullable=True, index=True)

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
    common_name_pl = Column(String, nullable=True)  # Polish common name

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


class BirdOccurrence(Base):
    """
    Raw bird occurrences imported from GBIF CSV files.
    Independent of stations, joined via spatial SQL queries.
    """
    __tablename__ = "bird_occurrences"

    id = Column(Integer, primary_key=True, index=True)
    gbif_id = Column(BigInteger, unique=True, index=True)  # Unique ID from GBIF
    bird_id = Column(Integer, ForeignKey("birds.id"), nullable=False)

    # Coordinates of the observation
    latitude = Column(Numeric(precision=9, scale=6), nullable=False, index=True)
    longitude = Column(Numeric(precision=9, scale=6), nullable=False, index=True)

    # Date of observation
    observation_date = Column(Date, nullable=False, index=True)

    # Relationship to the Bird model
    bird = relationship("Bird")