
import concurrent.futures

from loguru import logger

from ingestion.sources.census import ingest_census
from ingestion.sources.crime import ingest_crime
from ingestion.sources.property import ingest_property

DAILY_SOURCES = [
    ("census", ingest_census),
    ("parcels", ingest_property),
    ("crime", ingest_crime),
]



def run_source(name: str, fn) -> tuple[str, int | dict | None, Exception | None]:
    
    logger.info(f"[loader] Starting {name} ingestion...")
    try:
        result = fn()
        logger.info(f"[loader] {name} complete — {result} rows written")
        return name, result, None
    except Exception as e:
        logger.error(f"[loader] {name} failed: {e}")
        return name, None, e



def run_daily_ingestion() -> dict[str, str]:
   
    logger.info("[loader] Starting daily ingestion — Census, Parcels, Crime")
    logger.info("[loader] Note: Zillow (monthly) and Redfin (weekly) run on separate schedules")

    results = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        # Submit all sources simultaneously
        futures = {
            executor.submit(run_source, name, fn): name
            for name, fn in DAILY_SOURCES
        }

        # Collect results as each completes
        for future in concurrent.futures.as_completed(futures):
            name, result, error = future.result()

            if error is not None:
                results[name] = f"failed: {error}"
            else:
                # Census returns dict, others return int
                if isinstance(result, dict):
                    total = sum(result.values())
                    results[name] = f"success: {total} rows ({result})"
                else:
                    results[name] = f"success: {result} rows"

    # Final summary
    logger.info("[loader] Daily ingestion complete:")
    for source, status in results.items():
        logger.info(f"  {source}: {status}")

    failed = [s for s, r in results.items() if r.startswith("failed")]
    if failed:
        logger.error(f"[loader] {len(failed)} source(s) failed: {failed}")
    else:
        logger.info("[loader] All sources completed successfully")

    return results


if __name__ == "__main__":
    results = run_daily_ingestion()