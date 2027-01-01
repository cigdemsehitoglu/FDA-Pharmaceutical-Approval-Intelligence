import sqlite3

import pandas as pd
import pytest

from src.build_database import (
    REQUIRED_COLUMNS,
    build_database,
    validate_product_master,
)


def valid_product_master() -> pd.DataFrame:
    rows = [
        {
            "ApplNo": "000001",
            "ProductNo": "001",
            "ApplType": "NDA",
            "SponsorName": "Example Pharma",
            "DrugName": "EXAMPLE TABLET",
            "ActiveIngredient": "EXAMPLE",
            "Form": "TABLET;ORAL",
            "Approval_Date": "Apr 12, 2023",
            "OrangeBook_match": "both",
            "RLD": "Yes",
            "RS": "No",
            "TE_Code": "AB",
            "Type": "RX",
        },
        {
            "ApplNo": "000002",
            "ProductNo": "001",
            "ApplType": "ANDA",
            "SponsorName": "Another Pharma",
            "DrugName": "SAMPLE CAPSULE",
            "ActiveIngredient": "SAMPLE",
            "Form": "CAPSULE;ORAL",
            "Approval_Date": "May 2, 2022",
            "OrangeBook_match": "left_only",
            "RLD": "",
            "RS": "",
            "TE_Code": "",
            "Type": "",
        },
    ]
    return pd.DataFrame(rows, columns=sorted(REQUIRED_COLUMNS))


def test_validate_product_master_returns_reconciled_counts():
    metrics = validate_product_master(valid_product_master())

    assert metrics == {
        "row_count": 2,
        "matched_rows": 1,
        "unmatched_rows": 1,
        "unique_product_keys": 2,
    }


def test_validate_product_master_rejects_missing_columns():
    dataframe = valid_product_master().drop(columns=["SponsorName"])

    with pytest.raises(ValueError, match="SponsorName"):
        validate_product_master(dataframe)


@pytest.mark.parametrize(
    "bad_key",
    [
        ("", "001"),
        ("000001", ""),
        ("   ", "001"),
    ],
)
def test_validate_product_master_rejects_incomplete_product_keys(bad_key):
    dataframe = valid_product_master()
    dataframe.loc[0, ["ApplNo", "ProductNo"]] = bad_key

    with pytest.raises(ValueError, match="incomplete"):
        validate_product_master(dataframe)


def test_validate_product_master_rejects_duplicate_product_keys():
    dataframe = valid_product_master()
    dataframe.loc[1, ["ApplNo", "ProductNo"]] = ["000001", "001"]

    with pytest.raises(ValueError, match="duplicate"):
        validate_product_master(dataframe)


def test_validate_product_master_rejects_unknown_match_status():
    dataframe = valid_product_master()
    dataframe.loc[0, "OrangeBook_match"] = "right_only"

    with pytest.raises(ValueError, match="OrangeBook_match"):
        validate_product_master(dataframe)


def test_build_database_creates_indexed_database_and_lineage_metadata(tmp_path):
    source = tmp_path / "product_master.csv"
    database = tmp_path / "nested" / "pharmacy.sqlite"
    valid_product_master().to_csv(source, index=False)

    result = build_database(source, database)

    assert database.is_file()
    assert result["row_count"] == 2
    assert result["matched_rows"] == 1
    assert result["unmatched_rows"] == 1
    assert len(result["source_sha256"]) == 64

    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM pharmaceutical_products"
        ).fetchone()[0] == 2
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"

        indexes = {
            row[1]
            for row in connection.execute(
                "PRAGMA index_list('pharmaceutical_products')"
            )
        }
        assert "ux_product_application" in indexes
        assert "idx_product_sponsor" in indexes
        assert "idx_product_orange_book_match" in indexes

        metadata = dict(
            connection.execute(
                "SELECT metadata_key, metadata_value FROM pipeline_metadata"
            ).fetchall()
        )
        assert metadata["schema_version"] == "1"
        assert metadata["source_file"] == "product_master.csv"
        assert metadata["source_sha256"] == result["source_sha256"]
        assert metadata["row_count"] == "2"


def test_failed_validation_does_not_replace_existing_database(tmp_path):
    source = tmp_path / "invalid.csv"
    database = tmp_path / "existing.sqlite"
    database.write_bytes(b"keep-existing-database")

    dataframe = valid_product_master()
    dataframe.loc[1, ["ApplNo", "ProductNo"]] = ["000001", "001"]
    dataframe.to_csv(source, index=False)

    with pytest.raises(ValueError, match="duplicate"):
        build_database(source, database)

    assert database.read_bytes() == b"keep-existing-database"


def test_build_database_rejects_missing_source(tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        build_database(tmp_path / "missing.csv", tmp_path / "database.sqlite")
