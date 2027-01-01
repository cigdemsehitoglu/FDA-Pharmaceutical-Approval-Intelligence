"""Machine-readable data-quality and source-lineage report for the FDA ETL."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPORT_SCHEMA_VERSION = "1"
VALID_ORANGE_BOOK_STATUSES = {"both", "left_only"}


def sha256_file(path: Path) -> str:
    """Calculate a streaming SHA-256 checksum for a source artifact."""

    digest = hashlib.sha256()
    with Path(path).open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _blank_count(values: pd.Series) -> int:
    return int(values.astype("string").fillna("").str.strip().eq("").sum())


def _distribution(values: pd.Series, missing_label: str = "MISSING") -> dict[str, int]:
    normalized = values.astype("string").fillna("").str.strip()
    normalized = normalized.mask(normalized.eq(""), missing_label)
    counts = normalized.value_counts(dropna=False)
    return {str(key): int(value) for key, value in counts.items()}


def build_etl_quality_report(
    products: pd.DataFrame,
    applications: pd.DataFrame,
    orange_book_products: pd.DataFrame,
    application_master: pd.DataFrame,
    product_master: pd.DataFrame,
    integration_metrics: dict[str, Any],
    source_files: dict[str, Path],
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Create a JSON-safe report describing ETL counts, checks, and lineage."""

    required_product_columns = {"ApplNo", "ProductNo", "ApplType", "OrangeBook_match"}
    missing_columns = sorted(required_product_columns.difference(product_master.columns))
    if missing_columns:
        raise ValueError(
            "Integrated product master is missing required columns: "
            + ", ".join(missing_columns)
        )

    if "ApplNo" not in products or "ProductNo" not in products:
        raise ValueError("FDA Products input must contain ApplNo and ProductNo.")
    if "ApplNo" not in applications or "ApplType" not in applications:
        raise ValueError("FDA Applications input must contain ApplNo and ApplType.")
    if not {"Appl_Type", "Appl_No", "Product_No"}.issubset(orange_book_products.columns):
        raise ValueError(
            "Orange Book products input must contain Appl_Type, Appl_No, and Product_No."
        )
    if "_merge" not in application_master:
        raise ValueError("Application master must contain the _merge indicator.")
    if "OrangeBook_match" not in product_master:
        raise ValueError("Product master must contain OrangeBook_match.")

    keys = product_master[["ApplNo", "ProductNo"]].astype("string").fillna("")
    keys = keys.apply(lambda column: column.str.strip())
    complete_key_mask = keys["ApplNo"].ne("") & keys["ProductNo"].ne("")
    complete_keys = keys.loc[complete_key_mask]

    match_statuses = set(
        product_master["OrangeBook_match"]
        .astype("string")
        .fillna("")
        .str.strip()
    )
    observed_match_counts = _distribution(product_master["OrangeBook_match"])
    matched_count = int(product_master["OrangeBook_match"].eq("both").sum())
    unmatched_count = int(product_master["OrangeBook_match"].eq("left_only").sum())

    checks = {
        "fda_product_row_count_preserved": len(product_master) == len(products),
        "complete_fda_product_keys_unique": not complete_keys.duplicated().any(),
        "orange_book_match_statuses_valid": match_statuses.issubset(
            VALID_ORANGE_BOOK_STATUSES
        ),
        "orange_book_match_counts_reconcile": (
            matched_count + unmatched_count == len(product_master)
        ),
        "application_join_row_count_preserved": len(application_master) == len(products),
    }

    source_manifest: dict[str, dict[str, Any]] = {}
    for source_name, source_path_value in sorted(source_files.items()):
        source_path = Path(source_path_value).expanduser().resolve()
        if not source_path.is_file():
            raise FileNotFoundError(
                f"Source artifact for {source_name!r} was not found: {source_path}"
            )
        source_manifest[source_name] = {
            "file_name": source_path.name,
            "size_bytes": source_path.stat().st_size,
            "sha256": sha256_file(source_path),
        }

    run_time = generated_at or datetime.now(timezone.utc)
    if run_time.tzinfo is None:
        raise ValueError("generated_at must be timezone-aware.")

    return {
        "report_schema_version": REPORT_SCHEMA_VERSION,
        "generated_at_utc": run_time.astimezone(timezone.utc).isoformat(),
        "overall_status": "PASS" if all(checks.values()) else "REVIEW",
        "source_lineage": source_manifest,
        "source_row_counts": {
            "drugs_at_fda_products": int(len(products)),
            "drugs_at_fda_applications": int(len(applications)),
            "orange_book_products": int(len(orange_book_products)),
        },
        "integration_row_counts": {
            "application_master": int(len(application_master)),
            "pharmaceutical_product_master": int(len(product_master)),
            "orange_book_matched": matched_count,
            "orange_book_unmatched": unmatched_count,
        },
        "key_quality": {
            "complete_product_keys": int(complete_key_mask.sum()),
            "incomplete_product_keys": int((~complete_key_mask).sum()),
            "duplicate_complete_product_keys": int(complete_keys.duplicated().sum()),
            "missing_application_numbers": _blank_count(product_master["ApplNo"]),
            "missing_product_numbers": _blank_count(product_master["ProductNo"]),
            "missing_application_types": _blank_count(product_master["ApplType"]),
        },
        "application_type_distribution": _distribution(product_master["ApplType"]),
        "orange_book_match_distribution": observed_match_counts,
        "integration_metrics": {
            str(key): int(value) if isinstance(value, (int,)) else value
            for key, value in integration_metrics.items()
        },
        "checks": checks,
    }


def write_etl_quality_report(
    report: dict[str, Any],
    output_path: Path,
) -> Path:
    """Write a complete JSON report atomically, preserving any prior report on failure."""

    target_path = Path(output_path).expanduser().resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.",
        suffix=".tmp",
        dir=target_path.parent,
        text=True,
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)

    try:
        with temporary_path.open("w", encoding="utf-8", newline="\n") as report_file:
            json.dump(
                report,
                report_file,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
                allow_nan=False,
            )
            report_file.write("\n")
        os.replace(temporary_path, target_path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return target_path
