from sqlalchemy import text
from app.db.base import Base
from app.db.engine import engine


def initialize_database() -> None:
    """Create the local schema for the current application version."""
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        for table, col, col_type in [
            ("transcript_sentences", "sequence", "INTEGER DEFAULT 1"),
            ("transcript_sentences", "timestamp", "REAL DEFAULT 0.0"),
            ("transcript_sentences", "evidence_status", "TEXT DEFAULT 'PENDING'"),
            ("report_exports", "format", "TEXT DEFAULT 'pdf'"),
            ("report_exports", "status", "TEXT DEFAULT 'COMPLETED'"),
            ("report_exports", "error_message", "TEXT"),
        ]:
            try:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
                conn.commit()
            except Exception:
                pass


def database_is_ready() -> bool:
    """Return whether the configured database can accept a connection."""
    try:
        with engine.connect():
            return True
    except Exception:
        return False
