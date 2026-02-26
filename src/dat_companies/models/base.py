"""SQLAlchemy base model."""
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from dat_companies.config import get_settings

settings = get_settings()

# Convention for constraint naming (helps with alembic migrations)
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models.

    All tables live in the ``dat`` schema (configurable via ``DB_SCHEMA``).
    """

    metadata = MetaData(
        schema=settings.db_schema,
        naming_convention=convention,
    )
