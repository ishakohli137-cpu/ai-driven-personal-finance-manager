"""MySQL connection management and parameterized query helpers."""

from contextlib import contextmanager
from decimal import Decimal
from datetime import date, datetime
import mysql.connector
from mysql.connector import pooling, Error

from backend.config import Config


_connection_pool = None


def get_connection_pool():
    """Initialize and return a singleton MySQL connection pool."""
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = pooling.MySQLConnectionPool(
            pool_name="ai_finance_pool",
            pool_size=10,
            pool_reset_session=True,
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
        )
    return _connection_pool


def reset_connection_pool():
    """Reset pool reference (useful for testing or credential changes)."""
    global _connection_pool
    _connection_pool = None


@contextmanager
def get_db_connection():
    """Yield a MySQL connection from the pool and ensure cleanup."""
    pool = get_connection_pool()
    conn = pool.get_connection()
    try:
        yield conn
    finally:
        if conn.is_connected():
            conn.close()


@contextmanager
def get_db_cursor(dictionary=True, commit=False):
    """Yield a MySQL cursor with automatic commit/rollback handling."""
    with get_db_connection() as conn:
        cursor = conn.cursor(dictionary=dictionary)
        try:
            yield cursor
            if commit:
                conn.commit()
        except Error:
            conn.rollback()
            raise
        finally:
            cursor.close()


def serialize_row(row):
    """Convert Decimal and date/datetime objects in a DB row to JSON-safe primitives."""
    if row is None:
        return None
    serialized = {}
    for key, value in row.items():
        if isinstance(value, Decimal):
            serialized[key] = float(value)
        elif isinstance(value, (date, datetime)):
            serialized[key] = value.isoformat()
        else:
            serialized[key] = value
    return serialized


def serialize_rows(rows):
    """Serialize a list of DB rows."""
    return [serialize_row(r) for r in rows]


def test_db_connection():
    """Verify MySQL database connectivity and return basic status."""
    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute("SELECT DATABASE() AS db_name, VERSION() AS version")
        return cursor.fetchone()
