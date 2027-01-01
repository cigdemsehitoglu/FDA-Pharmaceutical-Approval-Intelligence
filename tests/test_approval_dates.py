import pandas as pd
import pytest

from src.approval_dates import (
    STATUS_EXACT_DATE,
    STATUS_INVALID,
    STATUS_MISSING,
    STATUS_PRE_1982,
    parse_approval_dates,
)


def test_parses_exact_orange_book_approval_date():
    result = parse_approval_dates(pd.Series(["Apr 12, 2023"]))

    assert result.loc[0, "parsed_date"] == pd.Timestamp("2023-04-12")
    assert result.loc[0, "approval_year"] == 2023
    assert result.loc[0, "status"] == STATUS_EXACT_DATE


def test_preserves_pre_1982_historical_label_without_inventing_a_year():
    result = parse_approval_dates(pd.Series(["Approved Prior to Jan 1, 1982"]))

    assert pd.isna(result.loc[0, "parsed_date"])
    assert pd.isna(result.loc[0, "approval_year"])
    assert result.loc[0, "status"] == STATUS_PRE_1982
    assert result.loc[0, "normalized_value"] == "Approved Prior to Jan 1, 1982"


@pytest.mark.parametrize("value", ["", "   ", None, pd.NA])
def test_classifies_missing_approval_dates(value):
    result = parse_approval_dates(pd.Series([value], dtype="object"))

    assert pd.isna(result.loc[0, "parsed_date"])
    assert pd.isna(result.loc[0, "approval_year"])
    assert result.loc[0, "status"] == STATUS_MISSING


@pytest.mark.parametrize(
    "value",
    ["not a date", "2023-04-12", "Apr 31, 2023", "Approved before 1982"],
)
def test_classifies_unparseable_values_as_invalid(value):
    result = parse_approval_dates(pd.Series([value]))

    assert pd.isna(result.loc[0, "parsed_date"])
    assert pd.isna(result.loc[0, "approval_year"])
    assert result.loc[0, "status"] == STATUS_INVALID


def test_preserves_index_and_row_order_across_mixed_date_states():
    values = pd.Series(
        [
            "May 2, 2022",
            "Approved Prior to Jan 1, 1982",
            "",
            "invalid",
        ],
        index=[10, 20, 30, 40],
    )

    result = parse_approval_dates(values)

    assert result.index.tolist() == [10, 20, 30, 40]
    assert result["status"].tolist() == [
        STATUS_EXACT_DATE,
        STATUS_PRE_1982,
        STATUS_MISSING,
        STATUS_INVALID,
    ]
    assert result.loc[10, "approval_year"] == 2022


def test_rejects_non_series_input():
    with pytest.raises(TypeError, match="pandas Series"):
        parse_approval_dates(["Apr 12, 2023"])
