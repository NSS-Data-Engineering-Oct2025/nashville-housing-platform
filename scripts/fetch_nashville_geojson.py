import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

import snowflake.connector

from ingestion.config import settings

REPO_ROOT   = Path(__file__).parent.parent
SEED_PATH   = REPO_ROOT / "housing_pipeline" / "seeds" / "nashville_valid_zips.csv"
OUTPUT_PATH = REPO_ROOT / "dashboard" / "nashville_zips.geojson"
STAGE_NAME  = "HOUSING_PIPELINE.PUBLIC.DASHBOARD_ASSETS"
STAGE_FILE  = "nashville_zips.geojson"


def load_nashville_zips() -> list[str]:
    with open(SEED_PATH, newline="") as f:
        reader = csv.DictReader(f)
        zips = [row["zip_code"].strip() for row in reader]
    print(f"  Loaded {len(zips)} zip codes from seed file")
    return zips


def fetch_geojson(zip_codes: list[str]) -> dict:
    zip_list = ",".join(f"'{z}'" for z in zip_codes)
    base_url = (
        "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
        "PUMA_TAD_TAZ_UGA_ZCTA/MapServer/4/query"
    )
    params = urllib.parse.urlencode({
        "where":     f"ZCTA5 IN ({zip_list})",
        "outFields": "ZCTA5",
        "outSR":     "4326",
        "f":         "geojson",
    })
    url = f"{base_url}?{params}"
    print(f"  Fetching GeoJSON from TIGERweb ({len(zip_codes)} zips)...")
    with urllib.request.urlopen(url, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    feature_count = len(data.get("features", []))
    print(f"  Received {feature_count} features")
    if feature_count < len(zip_codes) * 0.9:
        print(f"  WARNING: expected ~{len(zip_codes)} features, got {feature_count}")
    return data


def save_geojson(data: dict) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(data, f)
    size_kb = OUTPUT_PATH.stat().st_size / 1024
    print(f"  Saved to {OUTPUT_PATH} ({size_kb:.0f} KB)")


def upload_to_stage() -> None:
    conn = snowflake.connector.connect(**settings.snowflake_connect_kwargs(schema="PUBLIC"))
    cur = conn.cursor()

    cur.execute(f"""
        CREATE STAGE IF NOT EXISTS {STAGE_NAME}
            ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE')
            COMMENT = 'Static assets for Nashville Housing Platform dashboard'
    """)
    print(f"  Stage {STAGE_NAME} ready")

    cur.execute(f"""
        PUT file://{OUTPUT_PATH.absolute()}
            @{STAGE_NAME}
            AUTO_COMPRESS = FALSE
            OVERWRITE = TRUE
    """)
    rows = cur.fetchall()

    status = rows[0][6] if rows else "unknown"
    print(f"  PUT status: {status}")

    cur.close()
    conn.close()


if __name__ == "__main__":
    print("\n=== fetch_nashville_geojson.py ===\n")

    print("Step 1 — Loading zip codes from seed...")
    zips = load_nashville_zips()

    print("\nStep 2 — Fetching GeoJSON from TIGERweb...")
    geojson = fetch_geojson(zips)

    print("\nStep 3 — Saving to disk...")
    save_geojson(geojson)

    print("\nStep 4 — Uploading to Snowflake stage...")
    upload_to_stage()

    print("\n✅ Done. nashville_zips.geojson is in the stage and ready for the dashboard.")
    print(f"   Local copy kept at: {OUTPUT_PATH}")
    print("   Commit dashboard/nashville_zips.geojson to the repo as a static asset.\n")