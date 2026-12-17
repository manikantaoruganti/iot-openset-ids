from typing import Any

from sqlalchemy.ext.declarative import declarative_base

# Define a base class for all SQLAlchemy models
# This base class will have a `metadata` attribute that contains information
# about the database schema.
Base = declarative_base()

# Define a type alias for the Base class for convenience
DeclarativeBase = Any
