"""Build the dashboard SQLite database from the integrated FDA product master."""

from __future__ import annotations

import argparse
import hashlib
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "processed" / "pharmaceutical_product_master.csv"
DEFAULT_DATABASE = PROJECT_ROOT / "database" / "pharmaceutical_intelligence.db"
TABLE_NAME = "pharmaceutical_products"
SCHEMA_VERSION = "1"

# These fields are consumed by the dashboard and are therefore part of the
# minimum supported database contract. Additional source columns are retained.
REQUIRED_COLUMNS = {
    "ApplNo",
    "ProductNo",
    "ApplType",
    "SponsorName",
    "DrugName",
    "ActiveIngredient",
    "Form",
    "Approval_Date",
    "OrangeBook_match",
    "RLD",
    "RS",
    "TE_Code",
    "Type",
}


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file without loading it into memory."""

    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_product_master(dataframe: pd.DataFrame) -> dict[str, int]:
    """Validate the minimum dashboard contract and product-key integrity."""

    if dataframe.empty:
        raise ValueError("Product master is empty; refusing to build an empty database.")

    missing_columns = sorted(REQUIRED_COLUMNS.difference(dataframe.columns))
    if missing_columns:
        raise ValueError(
            "Product master is missing required columns: "
            + ", ".join(missing_columns)
        )

    keys = dataframe[["ApplNo", "ProductNo"]].astype("string").fillna("")
    incomplete_key_mask = (
        keys["ApplNo"].str.strip().eq("")
        | keys["ProductNo"].str.strip().eq("")
    )
    if incomplete_key_mask.any():
        raise ValueError(
            "Product master contains "
            f"{int(incomplete_key_mask.sum())} rows with incomplete "
            "(ApplNo, ProductNo) keys."
        )

    duplicate_mask = keys.duplicated(keep=False)
    if duplicate_mask.any():
        examples = (
            keys.loc[duplicate_mask]
            .drop_duplicates()
            .head(5)
            .to_dict(orient="records")
        )
        raise ValueError(
            "Product master contains duplicate (ApplNo, ProductNo) keys. "
            f"Examples: {examples}"
        )

    allowed_match_statuses = {"both", "left_only"}
    observed_statuses = set(
        dataframe["OrangeBook_match"].astype("string").fillna("").str.strip()
    )
    unexpected_statuses = sorted(observed_statuses - allowed_match_statuses)
    if unexpected_statuses:
        raise ValueError(
            "Unexpected OrangeBook_match values: "
            + ", ".join(repr(value) for value in unexpected_statuses)
        )

    return {
        "row_count": int(len(dataframe)),
        "matched_rows": int(
            dataframe["OrangeBook_match"].astype("string").eq("both").sum()
        ),
        "unmatched_rows": int(
            dataframe["OrangeBook_match"].astype("string").eq("left_only").sum()
        ),
        "unique_product_keys": int(len(keys.drop_duplicates())),
    }


def _write_database(
    dataframe: pd.DataFrame,
    source_path: Path,
    temporary_path: Path,
    source_sha256: str,
) -> dict[str, Any]:
    """Write and verify a complete database at a temporary path."""

    metadata = {
        "schema_version": SCHEMA_VERSION,
        "source_file": source_path.name,
        "source_sha256": source_sha256,
        "row_count": str(len(dataframe)),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    with sqlite3.connect(temporary_path) as connection:
        dataframe.to_sql(
            TABLE_NAME,
            connection,
            if_exists="fail",
            index=False,
        )

        # The composite product key is unique in the regulatory product grain.
        connection.execute(
            'CREATE UNIQUE INDEX ux_product_application '
            'ON pharmaceutical_products ("ApplNo", "ProductNo")'
        )
        connection.execute(
            'CREATE INDEX idx_product_sponsor '
            'ON pharmaceutical_products ("SponsorName")'
        )
        connection.execute(
            'CREATE INDEX idx_product_orange_book_match '
            'ON pharmaceutical_products ("OrangeBook_match")'
        )

        connection.execute(
            """
            CREATE TABLE pipeline_metadata (
                metadata_key TEXT PRIMARY KEY,
                metadata_value TEXT NOT NULL
            )
            """
        )
        connection.executemany(
            "INSERT INTO pipeline_metadata (metadata_key, metadata_value) VALUES (?, ?)",
            list(metadata.items()),
        )

        stored_rows = int(
            connection.execute(
                f"SELECT COUNT(*) FROM {TABLE_NAME}"
            ).fetchone()[0]
        )
        if stored_rows != len(dataframe):
            raise RuntimeError(
                f"SQLite row-count mismatch: expected {len(dataframe)}, got {stored_rows}."
            )

        integrity_result = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity_result != "ok":
            raise RuntimeError(f"SQLite integrity check failed: {integrity_result}")

        duplicate_count = int(
            connection.execute(
                """
                SELECT COUNT(*)
                FROM (
                    SELECT "ApplNo", "ProductNo"
                    FROM pharmaceutical_products
                    GROUP BY "ApplNo", "ProductNo"
                    HAVING COUNT(*) > 1
                )
                """
            ).fetchone()[0]
        )
        if duplicate_count:
            raise RuntimeError(
                f"SQLite contains {duplicate_count} duplicate product keys."
            )

    return {
        "database": str(temporary_path),
        "row_count": len(dataframe),
        "source_sha256": source_sha256,
        "metadata": metadata,
    }


def build_database(
    source_csv: Path = DEFAULT_SOURCE,
    database_path: Path = DEFAULT_DATABASE,
) -> dict[str, Any]:
    """Build a verified SQLite database and replace the target atomically.

    The existing database is left untouched if reading, validation, writing,
    index creation, or SQLite integrity checks fail.
    """

    source_path = Path(source_csv).expanduser().resolve()
    target_path = Path(database_path).expanduser().resolve()

    if not source_path.is_file():
        raise FileNotFoundError(f"Product master CSV not found: {source_path}")

    dataframe = pd.read_csv(
        source_path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )
    validation = validate_product_master(dataframe)
    source_sha256 = sha256_file(source_path)

    target_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.",
        suffix=".tmp",
        dir=target_path.parent,
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)

    try:
        result = _write_database(
            dataframe=dataframe,
            source_path=source_path,
            temporary_path=temporary_path,
            source_sha256=source_sha256,
        )
        os.replace(temporary_path, target_path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    result.update(
        {
            "database": str(target_path),
            "row_count": validation["row_count"],
            "matched_rows": validation["matched_rows"],
            "unmatched_rows": validation["unmatched_rows"],
            "unique_product_keys": validation["unique_product_keys"],
        }
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the Pharmacy Intelligence SQLite database."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help=f"Integrated product master CSV (default: {DEFAULT_SOURCE}).",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DATABASE,
        help=f"SQLite output path (default: {DEFAULT_DATABASE}).",
    )
    args = parser.parse_args(argv)

    result = build_database(args.source, args.database)
    print("SQLite database built and verified.")
    print(f"Database: {result['database']}")
    print(f"Rows: {result['row_count']:,}")
    print(f"Orange Book matched: {result['matched_rows']:,}")
    print(f"Orange Book unmatched: {result['unmatched_rows']:,}")
    print(f"Unique product keys: {result['unique_product_keys']:,}")
    print(f"Source SHA-256: {result['source_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
