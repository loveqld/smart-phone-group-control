"""
Database service for SQLite operations.

Provides database initialization, session management, and migration support.
"""

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

logger = logging.getLogger(__name__)


class DatabaseService:
    """
    SQLite database service with connection pooling and session management.

    Handles database initialization, schema creation, and provides
    context managers for database sessions.
    """

    def __init__(self, database_url: str, echo: bool = False):
        """
        Initialize database service.

        Args:
            database_url: SQLite database URL (e.g., "sqlite:///data/devices.db")
            echo: Whether to echo SQL statements (for debugging)
        """
        self.database_url = database_url
        self.echo = echo
        self.engine: Optional[Engine] = None
        self.SessionLocal: Optional[sessionmaker] = None

    def initialize(self) -> None:
        """
        Initialize database engine and create tables.

        Creates database file if it doesn't exist and sets up all tables
        defined in the models.
        """
        # Extract database path from URL
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.replace("sqlite:///", ""))
            db_path.parent.mkdir(parents=True, exist_ok=True)
            logger.info(f"Database directory created: {db_path.parent}")

        # Create engine with optimizations for SQLite
        self.engine = create_engine(
            self.database_url,
            echo=self.echo,
            connect_args={"check_same_thread": False},  # Allow multi-thread access
            poolclass=StaticPool,  # Use static pool for SQLite
        )

        # Enable foreign keys for SQLite
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        # Import models to register them with SQLAlchemy
        from src.models import Base

        # Create all tables
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database initialized successfully")

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Get a database session context manager.

        Yields:
            SQLAlchemy session

        Example:
            with db_service.get_session() as session:
                devices = session.query(Device).all()
        """
        if not self.SessionLocal:
            raise RuntimeError("Database not initialized. Call initialize() first.")

        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def execute_raw_sql(self, sql: str) -> None:
        """
        Execute raw SQL statement (for migrations).

        Args:
            sql: SQL statement to execute

        Example:
            db_service.execute_raw_sql("ALTER TABLE devices ADD COLUMN new_field TEXT")
        """
        if not self.engine:
            raise RuntimeError("Database not initialized. Call initialize() first.")

        with self.engine.connect() as conn:
            conn.execute(text(sql))
            conn.commit()
        logger.info(f"Executed SQL: {sql[:50]}...")

    def check_connection(self) -> bool:
        """
        Check if database connection is working.

        Returns:
            True if connection successful, False otherwise
        """
        try:
            if not self.engine:
                return False

            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database connection check failed: {e}")
            return False

    def get_table_info(self, table_name: str) -> list:
        """
        Get table schema information.

        Args:
            table_name: Name of the table

        Returns:
            List of column information dictionaries
        """
        if not self.engine:
            raise RuntimeError("Database not initialized. Call initialize() first.")

        with self.engine.connect() as conn:
            result = conn.execute(text(f"PRAGMA table_info({table_name})"))
            return [dict(row._mapping) for row in result]

    def close(self) -> None:
        """Close database connections and cleanup resources."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed")


# Singleton instance (initialized by application)
_db_service: Optional[DatabaseService] = None


def get_database_service() -> DatabaseService:
    """
    Get the global database service instance.

    Returns:
        DatabaseService instance

    Raises:
        RuntimeError: If database service not initialized
    """
    if _db_service is None:
        raise RuntimeError(
            "Database service not initialized. "
            "Call initialize_database() from application startup."
        )
    return _db_service


def initialize_database(database_url: str, echo: bool = False) -> DatabaseService:
    """
    Initialize the global database service.

    Args:
        database_url: SQLite database URL
        echo: Whether to echo SQL statements

    Returns:
        Initialized DatabaseService instance
    """
    global _db_service
    _db_service = DatabaseService(database_url, echo)
    _db_service.initialize()
    return _db_service
