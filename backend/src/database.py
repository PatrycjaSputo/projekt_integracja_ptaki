"""
Database Configuration Module.
Responsible for setting up the connection to the PostgreSQL database,
managing sessions, and defining the declarative base for SQLAlchemy models.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from .config import DATABASE_URL

# Safety check: Ensure the application cannot start without a valid database connection string.
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is required. "
                       "Ensure .env is present or variables are set.")

# Create the core interface to the database.
# This engine handles the connection pooling and dialect translations for PostgreSQL.
engine = create_engine(DATABASE_URL)

# Create a session factory. 
# 'autocommit=False' ensures we manually commit transactions (better for data integrity).
# 'autoflush=False' prevents premature writes to the database before committing.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all SQLAlchemy ORM models. 
# Our database tables in models.py will inherit from this Base.
Base = declarative_base()

def get_db():
    """
    Dependency generator for FastAPI endpoints.
    Provides a dedicated, independent database session per HTTP request.
    Ensures the connection is safely closed after the request is completed or if an error occurs.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()