import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "pharmaceutical_intelligence.db"


@st.cache_data
def load_data():
    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found: {DATABASE_PATH}"
        )

    with sqlite3.connect(DATABASE_PATH) as connection:
        dataframe = pd.read_sql_query(
            "SELECT * FROM pharmaceutical_products",
            connection
        )

    return dataframe


def get_database_info():
    with sqlite3.connect(DATABASE_PATH) as connection:
        row_count = connection.execute(
            "SELECT COUNT(*) FROM pharmaceutical_products"
        ).fetchone()[0]

    return {
        "database_path": str(DATABASE_PATH),
        "row_count": row_count
    }

