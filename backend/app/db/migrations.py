from app.db.base import Base
from app.db.engine import engine


def initialize_database() -> None:
    """Create the local schema for the current application version."""
    Base.metadata.create_all(bind=engine)


def database_is_ready() -> bool:
    """Return whether the configured database can accept a connection."""
    try:
        with engine.connect():
            return True
    except Exception:
        return False
