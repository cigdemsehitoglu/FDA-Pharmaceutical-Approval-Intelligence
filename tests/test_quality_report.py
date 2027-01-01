import json
from datetime import datetime, timezone

import pandas as pd
import pytest

from src.quality_report import (
    build_etl_quality_report,
    write_etl_quality_report,
)


def make_inputs():
    products = pd.DataFrame(
        [
            {"ApplNo": "000001", "ProductNo": "001"},
            {"ApplNo": "000002", "ProductNo": "001"},
            {"ApplNo": "", "ProductNo": "003"},
        ]
    )
    applications = pd.DataFrame(
        [
            {"ApplNo": "000001", "ApplType": "NDA"},
            {"ApplNo": "000002", "ApplType": "ANDA"},
        ]
    )
    orange_book = pd.DataFrame(
        [
            {"Appl_Type": "N", "Appl_No": "000001", "Product_No": "001"},
            {"Appl_Type": "A", "Appl_No": "000002", "Product_No": "001"},
        ]
    )
    application_master = pd.DataFrame(
        [
            {"ApplNo": "000001", "ApplType": "NDA", "_merge": "both"},
            {"ApplNo": "000002", "ApplType": "ANDA", "_merge": "both"},
            {"ApplNo": "", "ApplType": None, "_merge": "left_only"},
        ]
    )
    product_master = pd.DataFrame(
        [
            {"ApplNo": "000001", "ProductNo": "001", "ApplType": "NDA", "OrangeBook_match": "both"},
            {"ApplNo": "000002", "ProductNo": "001", "ApplType": "ANDA", "OrangeBook_match": "both"},
            {"ApplNo": "", "ProductNo": "003", "ApplType": "", "OrangeBook_match": "left_only"},
        ]
    )
    metrics = {
        "fda_product_rows": 3,
        "products_with_application_match": 2,
        "products_without_application_match": 1,
        "complete_fda_orange_book_keys": 2,
        "incomplete_fda_orange_book_keys": 1,
        "orange_book_rows_excluded_for_incomplete_keys": 0,
        "orange_book_matched_products": 2,
        "orange_book_unmatched_products": 1,
    }
    return products, applications, orange_book, application_master, product_master, metrics


def test_build_report_reconciles_counts_and_records_source_hashes(tmp_path):
    source = tmp_path / "Products.csv"
    source.write_text("ApplNo,ProductNo\n000001,001\n", encoding="utf-8")
    products, applications, orange_book, application_master, product_master, metrics = make_inputs()

    report = build_etl_quality_report(
        products,
        applications,
        orange_book,
        application_master,
        product_master,
        metrics,
        {"drugs_at_fda_products": source},
        generated_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
    )

    assert report["overall_status"] == "PASS"
    assert report["source_row_counts"]["drugs_at_fda_products"] == 3
    assert report["integration_row_counts"]["orange_book_matched"] == 2
    assert report["integration_row_counts"]["orange_book_unmatched"] == 1
    assert report["key_quality"]["incomplete_product_keys"] == 1
    assert report["key_quality"]["missing_application_types"] == 1
    assert report["application_type_distribution"] == {
        "NDA": 1,
        "ANDA": 1,
        "MISSING": 1,
    }
    assert len(report["source_lineage"]["drugs_at_fda_products"]["sha256"]) == 64
    assert all(report["checks"].values())


def test_report_flags_duplicate_complete_product_keys(tmp_path):
    products, applications, orange_book, application_master, product_master, metrics = make_inputs()
    product_master.loc[1, ["ApplNo", "ProductNo"]] = ["000001", "001"]
    report = build_etl_quality_report(
        products,
        applications,
        orange_book,
        application_master,
        product_master,
        metrics,
        {},
        generated_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
    )

    assert report["overall_status"] == "REVIEW"
    assert report["checks"]["complete_fda_product_keys_unique"] is False
    assert report["key_quality"]["duplicate_complete_product_keys"] == 1


def test_report_rejects_missing_source_artifact(tmp_path):
    products, applications, orange_book, application_master, product_master, metrics = make_inputs()

    with pytest.raises(FileNotFoundError, match="not found"):
        build_etl_quality_report(
            products,
            applications,
            orange_book,
            application_master,
            product_master,
            metrics,
            {"orange_book_products": tmp_path / "missing.csv"},
        )


def test_write_report_is_valid_json_and_returns_target_path(tmp_path):
    output = tmp_path / "reports" / "quality" / "quality.json"
    report = {"overall_status": "PASS", "source_row_counts": {"products": 3}}

    written = write_etl_quality_report(report, output)

    assert written == output.resolve()
    assert json.loads(written.read_text(encoding="utf-8")) == report


def test_failed_json_serialization_does_not_replace_previous_report(tmp_path):
    output = tmp_path / "quality.json"
    output.write_text('{"existing": true}\n', encoding="utf-8")

    with pytest.raises(ValueError):
        write_etl_quality_report({"invalid": float("nan")}, output)

    assert json.loads(output.read_text(encoding="utf-8")) == {"existing": True}
