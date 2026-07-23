"""
MySQL access layer.

Uses mysql-connector-python with a small connection pool.
Every query is parameterised (no string interpolation of user data).
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any, Dict, Iterable, List, Optional

import mysql.connector
from mysql.connector import errors as mysql_errors
from mysql.connector import pooling

from . import config

logger = logging.getLogger(__name__)

_pool: Optional[pooling.MySQLConnectionPool] = None


class DatabaseUnavailable(RuntimeError):
    """Raised when MySQL cannot be reached."""


def _connection_kwargs() -> Dict[str, Any]:
    return {
        "host": config.DB_HOST,
        "port": config.DB_PORT,
        "user": config.DB_USER,
        "password": config.DB_PASSWORD,
        "database": config.DB_NAME,
        "charset": "utf8mb4",
        "collation": "utf8mb4_general_ci",
        "autocommit": False,
        "use_pure": True,
    }


def init_pool() -> None:
    """Creates the pool at startup. Safe to call more than once."""
    global _pool
    if _pool is not None:
        return
    _pool = pooling.MySQLConnectionPool(
        pool_name="soil_nutrient_pool",
        pool_size=config.DB_POOL_SIZE,
        pool_reset_session=True,
        **_connection_kwargs(),
    )
    logger.info("MySQL pool created (%s@%s/%s).", config.DB_USER, config.DB_HOST, config.DB_NAME)


def get_raw_connection():
    """
    A single, non-pooled connection.

    Used during startup for reference-data loading, before the pool
    is necessarily available.
    """
    try:
        return mysql.connector.connect(**_connection_kwargs())
    except mysql_errors.Error as exc:
        raise DatabaseUnavailable(str(exc)) from exc


@contextmanager
def get_connection():
    """Yields a pooled connection, returning it to the pool afterwards."""
    global _pool
    if _pool is None:
        try:
            init_pool()
        except mysql_errors.Error as exc:
            raise DatabaseUnavailable(str(exc)) from exc

    try:
        connection = _pool.get_connection()
    except mysql_errors.Error as exc:
        raise DatabaseUnavailable(str(exc)) from exc

    try:
        yield connection
    finally:
        try:
            connection.close()
        except Exception:
            pass


@contextmanager
def transaction():
    """
    Yields a connection inside an explicit transaction.

    Commits on success, rolls back on any exception. This is what
    keeps the analysis, its nutrient rows, its fertilizer rows and
    the ml_retraining_dataset row atomic.
    """
    with get_connection() as connection:
        try:
            connection.start_transaction()
            yield connection
            connection.commit()
        except Exception:
            try:
                connection.rollback()
            except Exception:
                pass
            raise


def query_all(sql: str, params: Iterable[Any] = ()) -> List[Dict[str, Any]]:
    with get_connection() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()


def query_one(sql: str, params: Iterable[Any] = ()) -> Optional[Dict[str, Any]]:
    with get_connection() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchone()


def execute(sql: str, params: Iterable[Any] = ()) -> int:
    """Runs a write statement in its own transaction; returns lastrowid."""
    with transaction() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.lastrowid


def health_check() -> Dict[str, Any]:
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        return {"database": "connected"}
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)
        return {"database": "unavailable", "detail": type(exc).__name__}
