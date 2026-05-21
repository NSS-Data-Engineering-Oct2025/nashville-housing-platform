
from datetime import UTC, datetime

import snowflake.connector
from loguru import logger

from ingestion.config import settings


def get_snowflake_conn(schema: str = "RAW") -> snowflake.connector.SnowflakeConnection:
   
    kwargs = settings.snowflake_connect_kwargs()
    kwargs["schema"] = schema
    return snowflake.connector.connect(**kwargs)



def get_pipeline_state(source_name: str) -> dict:
   
    query = """
        SELECT watermark_date, last_etag
        FROM RAW.PIPELINE_STATE
        WHERE source_name = %s
    """
    with get_snowflake_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (source_name,))
        row = cursor.fetchone()

    if row is None:
        logger.warning(
            f"No PIPELINE_STATE row found for source '{source_name}'. "
            f"Run the INSERT statement to pre-populate."
        )
        return {"watermark_date": None, "last_etag": None}

    watermark_date, last_etag = row[0], row[1]

    if watermark_date:
        logger.info(
            f"[{source_name}] Watermark: {watermark_date} — incremental load"
        )
    else:
        logger.info(f"[{source_name}] No watermark — full history load")

    return {"watermark_date": watermark_date, "last_etag": last_etag}


def update_pipeline_state(
    source_name: str,
    watermark_date: str | None,
    last_etag: str | None,
) -> None:
    
    query = """
        UPDATE RAW.PIPELINE_STATE
        SET watermark_date = %s,
            last_etag      = %s,
            updated_at     = %s
        WHERE source_name = %s
    """
    updated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")

    with get_snowflake_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (watermark_date, last_etag, updated_at, source_name))
        conn.commit()

    logger.info(
        f"[{source_name}] Pipeline state updated — "
        f"watermark: {watermark_date}, etag: {last_etag}"
    )




def get_watermark(source_name: str) -> str | None:
   
    return get_pipeline_state(source_name)["watermark_date"]


def update_watermark(source_name: str, new_period: str) -> None:
    
    query = """
        UPDATE RAW.PIPELINE_STATE
        SET watermark_date = %s,
            updated_at     = %s
        WHERE source_name = %s
    """
    updated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")

    with get_snowflake_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (new_period, updated_at, source_name))
        conn.commit()

    logger.info(f"[{source_name}] Watermark updated to {new_period}")



def write_to_snowflake(
    rows: list[tuple],
    table: str,
    columns: list[str],
    schema: str = "RAW",
) -> int:
   
    if not rows:
        logger.warning(
            f"write_to_snowflake called with 0 rows for {table} — skipping"
        )
        return 0

    placeholders = ", ".join(["%s"] * len(columns))
    col_list = ", ".join(columns)
    query = f"INSERT INTO {schema}.{table} ({col_list}) VALUES ({placeholders})"

    BATCH_SIZE = 100_000
    total_written = 0

    with get_snowflake_conn(schema=schema) as conn:
        cursor = conn.cursor()
        for i in range(0, len(rows), BATCH_SIZE):
            batch = rows[i:i + BATCH_SIZE]
            cursor.executemany(query, batch)
            conn.commit()
            total_written += len(batch)
            logger.info(
                f"Wrote batch {i // BATCH_SIZE + 1}: "
                f"{len(batch):,} rows to {schema}.{table} "
                f"({total_written:,}/{len(rows):,} total)"
            )

    logger.info(f"Wrote {total_written:,} rows to {schema}.{table}")
    return total_written