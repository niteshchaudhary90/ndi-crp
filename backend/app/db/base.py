"""SQLAlchemy declarative base for NDI-CRP ORM models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class inherited by all ORM database models."""
