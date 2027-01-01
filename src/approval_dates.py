"""Consistent parsing and classification of FDA Orange Book approval dates."""

from __future__ import annotations

import pandas as pd

EXACT_DATE_FORMAT = "%b %d, %Y"
PRE_1982_PREFIX = "approved prior to"

STATUS_EXACT_DATE = "EXACT_DATE"
STATUS_PRE_1982 = "PRE_1982_LABEL"
STATUS_MISSING = "MISSING"
STATUS_INVALID = "INVALID"


def parse_approval_dates(values: pd.Series) -> pd.DataFrame:
    """Parse approval dates without collapsing distinct source states.

    Exact calendar dates use the Orange Book text format (for example,
    Apr 12, 2023). Historical labels such as Approved Prior to Jan 1, 1982
    remain separate from exact dates and are never assigned a fabricated year.
    Blank and unparseable values are also distinguished.

    The returned frame preserves the input index and row order.
    """

    if not isinstance(values, pd.Series):
        raise TypeError("values must be a pandas Series.")

    normalized = values.astype("string").fillna("").str.strip()
    missing_mask = normalized.eq("")
    pre_1982_mask = normalized.str.casefold().str.startswith(PRE_1982_PREFIX)

    parse_candidates = normalized.where(~(missing_mask | pre_1982_mask))
    parsed = pd.to_datetime(
        parse_candidates,
        format=EXACT_DATE_FORMAT,
        errors="coerce",
    )

    status = pd.Series(STATUS_INVALID, index=values.index, dtype="string")
    status.loc[missing_mask] = STATUS_MISSING
    status.loc[pre_1982_mask] = STATUS_PRE_1982
    status.loc[parsed.notna()] = STATUS_EXACT_DATE

    return pd.DataFrame(
        {
            "normalized_value": normalized,
            "parsed_date": parsed,
            "approval_year": parsed.dt.year.astype("Int64"),
            "status": status,
        },
        index=values.index,
    )
