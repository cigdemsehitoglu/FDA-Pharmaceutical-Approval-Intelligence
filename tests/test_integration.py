import pandas as pd
import pytest

from src.integration import integrate_product_records


def sample_inputs():
    products = pd.DataFrame(
        [
            {"ApplNo": "1", "ProductNo": "1", "DrugName": "MATCHED NDA"},
            {"ApplNo": "2", "ProductNo": "2", "DrugName": "MATCHED ANDA"},
            {"ApplNo": "3", "ProductNo": "1", "DrugName": "BLA NOT IN ORANGE BOOK"},
            {"ApplNo": "", "ProductNo": "4", "DrugName": "MISSING APPLICATION"},
            {"ApplNo": "5", "ProductNo": "", "DrugName": "MISSING PRODUCT NUMBER"},
        ]
    )
    applications = pd.DataFrame(
        [
            {"ApplNo": "000001", "ApplType": "NDA", "SponsorName": "Sponsor A"},
            {"ApplNo": "000002", "ApplType": "ANDA", "SponsorName": "Sponsor B"},
            {"ApplNo": "000003", "ApplType": "BLA", "SponsorName": "Sponsor C"},
            {"ApplNo": "", "ApplType": "NDA", "SponsorName": "Blank key lookup"},
            {"ApplNo": "000005", "ApplType": "NDA", "SponsorName": "Sponsor E"},
        ]
    )
    orange_book = pd.DataFrame(
        [
            {
                "Appl_Type": "N",
                "Appl_No": "000001",
                "Product_No": "001",
                "Trade_Name": "NDA PRODUCT",
            },
            {
                "Appl_Type": "A",
                "Appl_No": "000002",
                "Product_No": "002",
                "Trade_Name": "ANDA PRODUCT",
            },
            {
                "Appl_Type": "",
                "Appl_No": "",
                "Product_No": "",
                "Trade_Name": "INVALID EMPTY KEY ROW",
            },
        ]
    )
    return products, applications, orange_book


def test_integration_normalizes_identifiers_and_matches_nda_and_anda():
    products, applications, orange_book = sample_inputs()

    _, final, metrics = integrate_product_records(
        products, applications, orange_book
    )

    assert len(final) == len(products)
    assert final.loc[0, "OrangeBook_match"] == "both"
    assert final.loc[1, "OrangeBook_match"] == "both"
    assert final.loc[0, "OrangeBookApplNo"] == "000001"
    assert final.loc[0, "ProductNo"] == "001"
    assert final.loc[0, "OrangeBookType"] == "N"
    assert metrics["orange_book_matched_products"] == 2


def test_incomplete_identifiers_never_match_blank_or_incomplete_lookup_keys():
    products, applications, orange_book = sample_inputs()

    _, final, metrics = integrate_product_records(
        products, applications, orange_book
    )

    assert final.loc[2, "OrangeBook_match"] == "left_only"
    assert final.loc[3, "OrangeBook_match"] == "left_only"
    assert final.loc[4, "OrangeBook_match"] == "left_only"
    assert pd.isna(final.loc[3, "SponsorName"])
    assert metrics["incomplete_fda_orange_book_keys"] == 3
    assert metrics["orange_book_rows_excluded_for_incomplete_keys"] == 1


def test_application_lookup_blank_key_does_not_match_blank_fda_key():
    products, applications, orange_book = sample_inputs()

    application_master, _, _ = integrate_product_records(
        products, applications, orange_book
    )

    assert application_master.loc[3, "_merge"] == "left_only"
    assert pd.isna(application_master.loc[3, "SponsorName"])


def test_integration_preserves_fda_product_order():
    products, applications, orange_book = sample_inputs()

    _, final, _ = integrate_product_records(
        products, applications, orange_book
    )

    assert final["DrugName"].tolist() == products["DrugName"].tolist()


def test_duplicate_orange_book_product_keys_fail_explicitly():
    products, applications, orange_book = sample_inputs()
    duplicate = orange_book.iloc[[0]].copy()
    duplicate["Trade_Name"] = "DUPLICATE"
    orange_book = pd.concat([orange_book, duplicate], ignore_index=True)

    with pytest.raises(pd.errors.MergeError):
        integrate_product_records(products, applications, orange_book)


def test_duplicate_application_number_lookup_fails_explicitly():
    products, applications, orange_book = sample_inputs()
    applications = pd.concat(
        [applications, applications.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(pd.errors.MergeError):
        integrate_product_records(products, applications, orange_book)
