from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import date, datetime
from typing import Iterator

import pymysql
from pymysql.cursors import DictCursor

from prices import ScrapedPrice


TABLE_NAME = "macbook_air_m5_prices"


def get_db_config() -> dict[str, object]:
    missing = [name for name in ("MYSQL_HOST", "MYSQL_USER", "MYSQL_DATABASE") if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            "Missing MySQL configuration: " + ", ".join(missing) + ". Set MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, and MYSQL_DATABASE."
        )

    return {
        "host": os.environ["MYSQL_HOST"],
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.environ["MYSQL_USER"],
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.environ["MYSQL_DATABASE"],
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": True,
    }


@contextmanager
def connect() -> Iterator[pymysql.connections.Connection]:
    connection = pymysql.connect(**get_db_config())
    try:
        yield connection
    finally:
        connection.close()


def ensure_schema(connection: pymysql.connections.Connection) -> None:
    sql = f"""
    CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
        id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
        snapshot_date DATE NOT NULL,
        source_name VARCHAR(64) NOT NULL,
        source_url VARCHAR(512) NOT NULL,
        product_name VARCHAR(255) NOT NULL,
        current_price DECIMAL(12,2) NULL,
        original_price DECIMAL(12,2) NULL,
        status VARCHAR(32) NOT NULL,
        summary TEXT NULL,
        captured_at DATETIME NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        UNIQUE KEY uniq_snapshot_source (snapshot_date, source_name),
        KEY idx_snapshot_date (snapshot_date),
        KEY idx_source_name (source_name)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """
    with connection.cursor() as cursor:
        cursor.execute(sql)


def upsert_snapshot(connection: pymysql.connections.Connection, snapshot_date: date, price: ScrapedPrice) -> None:
    sql = f"""
    INSERT INTO {TABLE_NAME} (
        snapshot_date,
        source_name,
        source_url,
        product_name,
        current_price,
        original_price,
        status,
        summary,
        captured_at
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        source_url = VALUES(source_url),
        product_name = VALUES(product_name),
        current_price = VALUES(current_price),
        original_price = VALUES(original_price),
        status = VALUES(status),
        summary = VALUES(summary),
        captured_at = VALUES(captured_at)
    """
    with connection.cursor() as cursor:
        cursor.execute(
            sql,
            (
                snapshot_date,
                price.source_name,
                price.source_url,
                price.product_name,
                price.current_price,
                price.original_price,
                price.status,
                price.summary,
                datetime.now(),
            ),
        )


def save_snapshots(connection: pymysql.connections.Connection, snapshot_date: date, snapshots: list[ScrapedPrice]) -> None:
    ensure_schema(connection)
    for snapshot in snapshots:
        upsert_snapshot(connection, snapshot_date, snapshot)


def fetch_latest_rows(connection: pymysql.connections.Connection) -> list[dict]:
    sql = f"""
    SELECT p.*
    FROM {TABLE_NAME} p
    JOIN (
        SELECT source_name, MAX(snapshot_date) AS snapshot_date
        FROM {TABLE_NAME}
        GROUP BY source_name
    ) latest
        ON latest.source_name = p.source_name
       AND latest.snapshot_date = p.snapshot_date
    ORDER BY p.source_name
    """
    with connection.cursor() as cursor:
        cursor.execute(sql)
        return list(cursor.fetchall())


def fetch_recent_rows(connection: pymysql.connections.Connection, limit: int = 30) -> list[dict]:
    sql = f"""
    SELECT *
    FROM {TABLE_NAME}
    ORDER BY snapshot_date DESC, source_name
    LIMIT %s
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, (limit,))
        return list(cursor.fetchall())