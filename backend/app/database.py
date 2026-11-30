"""SQLite via SQLAlchemy. SQLite keeps the Pi self-contained (no DB server to run)."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
# Loaded here (not only in main.py) so scripts like `python -m app.seed` see the same settings.
load_dotenv(BACKEND_DIR / ".env")

# Absolute default so the same file is used whichever folder the server is started from.
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(BACKEND_DIR / 'tambot.db').as_posix()}"

# FastAPI serves requests from a thread pool; SQLite refuses cross-thread use by default.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_conn, _record):
    # SQLite ignores foreign keys (and ON DELETE CASCADE) unless each connection turns them on.
    if DATABASE_URL.startswith("sqlite"):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: one session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
