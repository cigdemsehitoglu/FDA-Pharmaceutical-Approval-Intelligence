"""Identifier-safe integration of FDA Drugs@FDA and Orange Book product records."""

from __future__ import annotations

import pandas as pd

APPLICATION_TYPE_MAP = {
    "ANDA": "A",
    "NDA": "N",
}

PRODUCT_COLUMNS = {"ApplNo", "ProductNo"}
APPLICATION_COLUMNS = {"ApplNo", "ApplType"}
ORANGE_BOOK_COLUMNS = {"Appl_Type", "Appl_No", "Product_No"}


def _require_columns(dataframe: pd.DataFrame, required: set[str], source_name: str) -> None:
    missing = sorted(required.difference(dataframe.columns))
    if missing:
        raise ValueError(
            f"{source_name} is missing required columns: {', '.join(missing)}"
        )


def _normalize_identifier(values: pd.Series, width: int) -> pd.Series:
    """Trim an identifier and left-pad it while preserving missing values as empty."""

    normalized = values.astype("string").fillna("").str.strip()
    return normalized.where(normalized.eq(""), normalized.str.zfill(width))


def integrate_product_records(
    products: pd.DataFrame,
    applications: pd.DataFrame,
    orange_book_products: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Join FDA product and application records to Orange Book product records.

    Empty or incomplete identifiers are excluded from the right-hand matching
    candidates. FDA product rows are retained and explicitly marked unmatched;
    an empty key can never match another empty key.
    """

    _require_columns(products, PRODUCT_COLUMNS, "Drugs@FDA Products")
    _require_columns(applications, APPLICATION_COLUMNS, "Drugs@FDA Applications")
    _require_columns(orange_book_products, ORANGE_BOOK_COLUMNS, "Orange Book products")

    normalized_products = products.copy()
    normalized_applications = applications.copy()
    normalized_orange_book = orange_book_products.copy()

    normalized_products["ApplNo"] = _normalize_identifier(
        normalized_products["ApplNo"], 6
    )
    normalized_products["ProductNo"] = _normalize_identifier(
        normalized_products["ProductNo"], 3
    )
    normalized_applications["ApplNo"] = _normalize_identifier(
        normalized_applications["ApplNo"], 6
    )
    normalized_orange_book["Appl_No"] = _normalize_identifier(
        normalized_orange_book["Appl_No"], 6
    )
    normalized_orange_book["Product_No"] = _normalize_identifier(
        normalized_orange_book["Product_No"], 3
    )
    normalized_orange_book["Appl_Type"] = (
        normalized_orange_book["Appl_Type"].astype("string").fillna("").str.strip()
    )

    # A blank application identifier in the lookup table must not match blank
    # product identifiers in the FDA source.
    valid_applications = normalized_applications.loc[
        normalized_applications["ApplNo"].ne("")
    ].copy()

    application_master = normalized_products.merge(
        valid_applications,
        on="ApplNo",
        how="left",
        validate="many_to_one",
        indicator="_merge",
    )
    application_master["OrangeBookType"] = (
        application_master["ApplType"]
        .astype("string")
        .fillna("")
        .str.strip()
        .str.upper()
        .map(APPLICATION_TYPE_MAP)
        .fillna("")
    )
    application_master["OrangeBookApplNo"] = application_master["ApplNo"]

    application_master["_etl_row_order"] = range(len(application_master))
    left_key_columns = ["OrangeBookType", "OrangeBookApplNo", "ProductNo"]
    right_key_columns = ["Appl_Type", "Appl_No", "Product_No"]

    valid_left_mask = application_master[left_key_columns].apply(
        lambda column: column.astype("string").fillna("").str.strip().ne("")
    ).all(axis=1)
    valid_right_mask = normalized_orange_book[right_key_columns].apply(
        lambda column: column.astype("string").fillna("").str.strip().ne("")
    ).all(axis=1)

    valid_left = application_master.loc[valid_left_mask].copy()
    invalid_left = application_master.loc[~valid_left_mask].copy()
    valid_right = normalized_orange_book.loc[valid_right_mask].copy()

    # Enforce a one-to-one product-grain match among rows with complete keys.
    matched_or_unmatched = valid_left.merge(
        valid_right,
        left_on=left_key_columns,
        right_on=right_key_columns,
        how="left",
        validate="one_to_one",
        indicator="OrangeBook_match",
        suffixes=("_FDA", "_OB"),
    )

    # Carry incomplete-key FDA rows through the same output schema without
    # allowing them to participate in a join.
    invalid_key_results = invalid_left.merge(
        valid_right.iloc[0:0],
        left_on=left_key_columns,
        right_on=right_key_columns,
        how="left",
        validate="many_to_one",
        indicator="OrangeBook_match",
        suffixes=("_FDA", "_OB"),
    )

    final = (
        pd.concat(
            [matched_or_unmatched, invalid_key_results],
            ignore_index=True,
            sort=False,
        )
        .sort_values("_etl_row_order")
        .drop(columns=["_etl_row_order"])
        .reset_index(drop=True)
    )

    if len(application_master) != len(products) or len(final) != len(products):
        raise RuntimeError(
            "Integration changed the FDA product row count: "
            f"source={len(products)}, applications={len(application_master)}, "
            f"integrated={len(final)}."
        )

    metrics = {
        "fda_product_rows": int(len(products)),
        "products_with_application_match": int(
            application_master["_merge"].eq("both").sum()
        ),
        "products_without_application_match": int(
            application_master["_merge"].eq("left_only").sum()
        ),
        "complete_fda_orange_book_keys": int(valid_left_mask.sum()),
        "incomplete_fda_orange_book_keys": int((~valid_left_mask).sum()),
        "orange_book_rows_excluded_for_incomplete_keys": int(
            (~valid_right_mask).sum()
        ),
        "orange_book_matched_products": int(
            final["OrangeBook_match"].eq("both").sum()
        ),
        "orange_book_unmatched_products": int(
            final["OrangeBook_match"].eq("left_only").sum()
        ),
    }

    clean_application_master = application_master.drop(
        columns=["_etl_row_order"]
    )
    return clean_application_master, final, metrics
