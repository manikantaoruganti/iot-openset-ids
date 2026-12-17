import os
import re
import logging
from contextlib import asynccontextmanager

from sqlalchemy import text, event
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings

logger = logging.getLogger(__name__)

def get_async_database_url(url: str) -> str:
    """Ensures an async driver is specified for SQLite URLs."""
    if url.startswith("sqlite:///") and not url.startswith("sqlite+"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    return url

db_url = get_async_database_url(settings.DATABASE_URL)

# Ensure directory for SQLite database file exists
if "sqlite" in db_url:
    match = re.match(r"^sqlite(?:\+[a-z0-9]+)?:///(.+)$", db_url)
    if match:
        db_path = match.group(1)
        if db_path != ":memory:":
            db_dir = os.path.dirname(os.path.abspath(db_path))
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)

# Create an asynchronous database engine
# Use NullPool to avoid issues with SQLite and async connections in some environments
# `connect_args={"check_same_thread": False}` is necessary for SQLite to allow multiple threads
# to access the same connection, which is often the case with web servers.
engine = create_async_engine(
    db_url,
    poolclass=NullPool,
    connect_args={"check_same_thread": False, "timeout": 30} if "sqlite" in db_url else {},
)


def configure_sqlite_connection(target_engine):
    """Configures WAL mode, foreign keys, and busy timeout on SQLite engines."""
    if "sqlite" not in str(target_engine.url):
        return

    @event.listens_for(target_engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("PRAGMA journal_mode = WAL")
            cursor.execute("PRAGMA synchronous = NORMAL")
            cursor.execute("PRAGMA busy_timeout = 15000")
        finally:
            cursor.close()


configure_sqlite_connection(engine)

# Create a configured "Session" class
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False, # Keep objects fresh after commit
)

async def connect_to_db():
    """
    Initializes the database connection and ensures tables exist.
    This function is called during application startup via the lifespan event.
    """
    try:
        await create_tables()
        async with AsyncSessionLocal() as session:
            # A simple query to check if the database is accessible
            await session.execute(text("SELECT 1"))
        logger.info("Database connection pool initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to connect to the database: {e}")
        # Allow the application to start up so health endpoints can report status

async def close_db_connection():
    """
    Closes the database connection pool.
    This function is called during application shutdown via the lifespan event.
    """
    await engine.dispose()
    logger.info("Database connection pool closed.")

@asynccontextmanager
async def get_db_session() -> AsyncSession:
    """
    Dependency function to provide a database session to API endpoints or services.
    Ensures the session is closed after use.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            # The 'async with' statement handles session closing automatically
            pass

async def get_db_health() -> bool:
    """
    Dependency function to check database health.
    Returns True if the database is accessible, False otherwise.
    """
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

# Function to create tables if they don't exist and run non-destructive schema migrations
async def create_tables():
    """
    Creates all tables defined in the SQLAlchemy models and applies
    idempotent schema migrations to ensure column synchronization.
    """
    from app.db.base import Base
    from app.db.models import Dataset, Analysis, Model, FlowPrediction
    async with engine.begin() as conn:
        logger.info("Creating database tables if not existing...")
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created.")

        # Non-destructive migrations for existing SQLite databases
        def check_and_apply_migrations(connection):
            if connection.dialect.name != "sqlite":
                return

            def get_cols(table_name: str):
                res = connection.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
                return {row[1] for row in res}

            analyses_cols = get_cols("analyses")
            if analyses_cols:
                analyses_alters = [
                    ("status", "ALTER TABLE analyses ADD COLUMN status VARCHAR NOT NULL DEFAULT 'completed'"),
                    ("total_rows", "ALTER TABLE analyses ADD COLUMN total_rows INTEGER"),
                    ("processed_rows", "ALTER TABLE analyses ADD COLUMN processed_rows INTEGER NOT NULL DEFAULT 0"),
                    ("failed_rows", "ALTER TABLE analyses ADD COLUMN failed_rows INTEGER NOT NULL DEFAULT 0"),
                    ("error_message", "ALTER TABLE analyses ADD COLUMN error_message VARCHAR"),
                    ("started_at", "ALTER TABLE analyses ADD COLUMN started_at DATETIME"),
                    ("completed_at", "ALTER TABLE analyses ADD COLUMN completed_at DATETIME"),
                    ("updated_at", "ALTER TABLE analyses ADD COLUMN updated_at DATETIME"),
                ]
                for col_name, ddl in analyses_alters:
                    if col_name not in analyses_cols:
                        logger.info(f"Migrating schema: adding '{col_name}' column to 'analyses'...")
                        connection.execute(text(ddl))

            flow_cols = get_cols("flow_predictions")
            if flow_cols:
                flow_alters = [
                    ("protocol", "ALTER TABLE flow_predictions ADD COLUMN protocol VARCHAR DEFAULT 'OTHER'"),
                    ("duration", "ALTER TABLE flow_predictions ADD COLUMN duration FLOAT DEFAULT 0.0"),
                    ("rate", "ALTER TABLE flow_predictions ADD COLUMN rate FLOAT DEFAULT 0.0"),
                ]
                for col_name, ddl in flow_alters:
                    if col_name not in flow_cols:
                        logger.info(f"Migrating schema: adding '{col_name}' column to 'flow_predictions'...")
                        connection.execute(text(ddl))

                # Ensure performance & deduplication indexes exist on migrated tables
                index_ddls = [
                    "CREATE INDEX IF NOT EXISTS idx_analyses_status ON analyses (status)",
                    "CREATE INDEX IF NOT EXISTS idx_analyses_timestamp ON analyses (timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_analysis_flow ON flow_predictions (analysis_id, flow_index)",
                    "CREATE INDEX IF NOT EXISTS idx_analysis_category_flow ON flow_predictions (analysis_id, category, flow_index)",
                    "CREATE INDEX IF NOT EXISTS idx_analysis_prediction ON flow_predictions (analysis_id, prediction)",
                    "CREATE INDEX IF NOT EXISTS idx_analysis_confidence ON flow_predictions (analysis_id, confidence)",
                    "CREATE INDEX IF NOT EXISTS idx_analysis_protocol ON flow_predictions (analysis_id, protocol)",
                ]
                for ddl in index_ddls:
                    connection.execute(text(ddl))
                try:
                    connection.execute(
                        text(
                            "CREATE UNIQUE INDEX IF NOT EXISTS uq_analysis_flow_index "
                            "ON flow_predictions (analysis_id, flow_index)"
                        )
                    )
                except Exception as idx_err:
                    logger.warning(f"Could not create unique index uq_analysis_flow_index on legacy DB: {idx_err}")

        await conn.run_sync(check_and_apply_migrations)

# Example of how to run create_tables (e.g., via a script or manually)
# async def main():
#     await create_tables()
#
# if __name__ == "__main__":
#     import asyncio
#     asyncio.run(main())
