
from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for import_path in (PROJECT_ROOT, Path(__file__).resolve().parent):
    if str(import_path) not in sys.path:
        sys.path.insert(0, str(import_path))

from src.approval_dates import parse_approval_dates
from utils.data import load_data, get_database_info

st.set_page_config(
    page_title="FDA Pharmaceutical Intelligence",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --------------------------------------------------
# DESIGN SYSTEM
# --------------------------------------------------

NAVY = "#17365D"
BLUE = "#3979D6"
TEAL = "#159A9C"
ORANGE = "#E49A45"
PALETTE = [BLUE, TEAL, ORANGE, "#8295B5", "#6C78A8"]

st.markdown("""
<style>
.stApp {
    background: #F4F7FB;
    color: #26364A;
}
header[data-testid="stHeader"] {
    background: rgba(244,247,251,0.92);
}
.block-container {
    max-width: 1600px;
    padding: 1.5rem 2.5rem 3rem;
}
h1, h2, h3 {
    color: #17365D !important;
    letter-spacing: -0.4px;
}
h1 {
    font-size: 2.35rem !important;
    font-weight: 750 !important;
}
h2 {
    font-size: 1.45rem !important;
    font-weight: 700 !important;
}
h3 {
    font-size: 1.05rem !important;
    font-weight: 650 !important;
}
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E3EAF2;
    border-radius: 12px;
    padding: 17px 18px;
    box-shadow: 0 3px 12px rgba(23,54,93,0.045);
    min-height: 112px;
}
div[data-testid="stMetricLabel"] {
    color: #64748B;
    font-size: 0.83rem;
    font-weight: 600;
}
div[data-testid="stMetricValue"] {
    color: #17365D;
    font-weight: 750;
}
div[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid #E5EAF0;
    border-radius: 12px;
    padding: 8px;
    box-shadow: 0 3px 12px rgba(23,54,93,0.035);
}
div[data-testid="stDataFrame"] {
    border: 1px solid #E3EAF2;
    border-radius: 10px;
    overflow: hidden;
}
.filter-panel {
    background: #FFFFFF;
    border: 1px solid #E3EAF2;
    border-radius: 12px;
    padding: 12px 16px 2px;
    margin: 8px 0 18px;
}
.eyebrow {
    color: #3979D6;
    font-size: 0.75rem;
    font-weight: 750;
    letter-spacing: 1.5px;
}
.subtitle {
    color: #64748B;
    font-size: 0.98rem;
}
.section-label {
    color: #64748B;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 1.1px;
    margin-bottom: 4px;
}
div[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #E3EAF2;
    border-radius: 10px;
}
hr {
    border-color: #E3EAF2;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# DATA LOADING AND PREPARATION
# --------------------------------------------------

@st.cache_data
def get_data():
    data = load_data().copy()

    for column in data.columns:
        if data[column].dtype == "object":
            data[column] = (
                data[column]
                .fillna("")
                .astype(str)
                .str.strip()
            )

    # Keep exact dates, historical pre-1982 labels, missing values, and
    # malformed values distinguishable for trend analysis and quality review.
    approval_dates = parse_approval_dates(data["Approval_Date"])
    data["Approval_Parsed"] = approval_dates["parsed_date"]
    data["Approval_Year"] = approval_dates["approval_year"]
    data["Approval_Date_Status"] = approval_dates["status"]

    return data


try:
    df = get_data()
    db_info = get_database_info()
except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()

required_columns = [
    "ApplNo",
    "ProductNo",
    "ApplType",
    "SponsorName",
    "DrugName",
    "ActiveIngredient",
    "Form",
    "Approval_Date",
    "Approval_Parsed",
    "Approval_Year",
    "Approval_Date_Status",
    "OrangeBook_match",
    "RLD",
    "RS",
    "TE_Code",
    "Type"
]

missing_columns = [c for c in required_columns if c not in df.columns]

if missing_columns:
    st.error(f"Required database columns are missing: {missing_columns}")
    st.stop()

database_row_count = (
    db_info.get("row_count", len(df))
    if isinstance(db_info, dict)
    else len(df)
)

# --------------------------------------------------
# CHART HELPERS
# --------------------------------------------------

def chart_layout(fig, height=350):
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial",
            color="#34445A",
            size=11
        ),
        title=dict(
            font=dict(size=15, color=NAVY),
            x=0.03,
            xanchor="left"
        ),
        margin=dict(l=18, r=22, t=58, b=28),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#EDF1F5", zeroline=False)
    return fig


def distribution_chart(data, column, title, label):
    values = (
        data[column]
        .replace("", "Unknown")
        .value_counts()
        .rename_axis(label)
        .reset_index(name="Product Records")
    )

    if values.empty:
        fig = px.pie(
            title=title,
            names=[],
            values=[]
        )
        return chart_layout(fig)

    fig = px.pie(
        values,
        names=label,
        values="Product Records",
        hole=0.62,
        title=title,
        color_discrete_sequence=PALETTE
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate=(
            "%{label}<br>"
            "%{value:,} product records"
            "<extra></extra>"
        )
    )

    return chart_layout(fig)


def horizontal_chart(data, column, title, limit=15):
    counts = (
        data[column]
        .replace("", "Unknown")
        .value_counts()
        .head(limit)
        .sort_values()
        .rename_axis("Category")
        .reset_index(name="Product Records")
    )

    fig = px.bar(
        counts,
        x="Product Records",
        y="Category",
        orientation="h",
        title=title,
        text="Product Records",
        color_discrete_sequence=[BLUE]
    )

    fig.update_traces(
        texttemplate="%{text:,}",
        textposition="outside",
        cliponaxis=False
    )

    return chart_layout(
        fig,
        max(330, len(counts) * 27)
    )


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    '<div class="eyebrow">'
    'REGULATORY DATA INTELLIGENCE PLATFORM'
    '</div>',
    unsafe_allow_html=True
)

st.title("FDA Pharmaceutical Intelligence")

st.markdown(
    '<div class="subtitle">'
    'Pharmaceutical approvals, product records, sponsor intelligence '
    '& Orange Book analytics'
    '</div>',
    unsafe_allow_html=True
)

st.write("")

# --------------------------------------------------
# GLOBAL FILTERS
# --------------------------------------------------

st.markdown(
    '<div class="filter-panel">',
    unsafe_allow_html=True
)

st.markdown("**GLOBAL FILTERS**")

filter1, filter2, filter3, filter4 = st.columns(
    [1, 1.5, 1.2, 1.2]
)

application_options = sorted(
    x for x in df["ApplType"].unique() if x
)

sponsor_options = sorted(
    x for x in df["SponsorName"].unique() if x
)

year_options = sorted(
    int(x)
    for x in df["Approval_Year"].dropna().unique()
)

match_options = sorted(
    x for x in df["OrangeBook_match"].unique() if x
)

with filter1:
    selected_types = st.multiselect(
        "Application Type",
        application_options,
        default=application_options
    )

with filter2:
    selected_sponsors = st.multiselect(
        "Pharmaceutical Sponsor",
        sponsor_options,
        default=[]
    )

with filter3:
    selected_years = st.multiselect(
        "Approval Year",
        year_options,
        default=[]
    )

with filter4:
    selected_matches = st.multiselect(
        "Integration Status",
        match_options,
        default=match_options
    )

st.markdown("</div>", unsafe_allow_html=True)

# --------------------------------------------------
# APPLY FILTERS
# --------------------------------------------------

filtered = df.copy()

if selected_types:
    filtered = filtered[
        filtered["ApplType"].isin(selected_types)
    ]
else:
    filtered = filtered.iloc[0:0]

if selected_sponsors:
    filtered = filtered[
        filtered["SponsorName"].isin(selected_sponsors)
    ]

if selected_years:
    filtered = filtered[
        filtered["Approval_Year"].isin(selected_years)
    ]

if selected_matches:
    filtered = filtered[
        filtered["OrangeBook_match"].isin(selected_matches)
    ]
else:
    filtered = filtered.iloc[0:0]

total = len(filtered)

# --------------------------------------------------
# 01 EXECUTIVE OVERVIEW
# --------------------------------------------------

st.markdown(
    '<div class="section-label">01 / EXECUTIVE OVERVIEW</div>',
    unsafe_allow_html=True
)

st.header("Portfolio at a Glance")

matched = (
    filtered["OrangeBook_match"] == "both"
).sum()

unmatched = (
    filtered["OrangeBook_match"] == "left_only"
).sum()

match_rate = matched / total * 100 if total else 0

sponsor_count = (
    filtered["SponsorName"]
    .replace("", pd.NA)
    .nunique()
)

application_count = (
    filtered["ApplNo"]
    .replace("", pd.NA)
    .nunique()
)

k1, k2, k3, k4, k5 = st.columns(5)

k1.metric("Product Records", f"{total:,}")
k2.metric("Orange Book Matches", f"{matched:,}")
k3.metric("Match Rate", f"{match_rate:.2f}%")
k4.metric("Unique Application Numbers", f"{application_count:,}")
k5.metric("Sponsors Represented", f"{sponsor_count:,}")

st.caption(
    "Product records, application numbers and sponsor counts are "
    "distinct measures and should not be treated as interchangeable."
)

# --------------------------------------------------
# 02 APPROVAL AND APPLICATION ANALYTICS
# --------------------------------------------------

st.markdown(
    '<div class="section-label">'
    '02 / APPROVAL & APPLICATION ANALYTICS'
    '</div>',
    unsafe_allow_html=True
)

st.header("Approval Trends & Product Composition")

left, right = st.columns(2)

with left:
    dated = filtered.dropna(
        subset=["Approval_Year"]
    )

    if not dated.empty:
        trend = (
            dated.groupby("Approval_Year")
            .size()
            .reset_index(name="Product Records")
        )

        trend["Approval_Year"] = (
            trend["Approval_Year"].astype(int)
        )

        fig = px.area(
            trend,
            x="Approval_Year",
            y="Product Records",
            markers=True,
            title="Annual Approval Trend",
            color_discrete_sequence=[BLUE]
        )

        fig.update_traces(
            line=dict(width=2.5),
            fillcolor="rgba(57,121,214,0.13)"
        )

        st.plotly_chart(
            chart_layout(fig, 370),
            width="stretch"
        )
    else:
        st.info("No valid approval dates in this selection.")

with right:
    st.plotly_chart(
        distribution_chart(
            filtered,
            "ApplType",
            "Application Type Distribution",
            "Application Type"
        ),
        width="stretch"
    )

left, right = st.columns(2)

with left:
    st.plotly_chart(
        horizontal_chart(
            filtered,
            "Form",
            "Top Dosage Forms",
            12
        ),
        width="stretch"
    )

with right:
    st.plotly_chart(
        distribution_chart(
            filtered,
            "Type",
            "Orange Book Product Type",
            "Product Type"
        ),
        width="stretch"
    )

pre_1982_records = (
    filtered["Approval_Date_Status"] == "PRE_1982_LABEL"
).sum()
invalid_approval_dates = (
    filtered["Approval_Date_Status"] == "INVALID"
).sum()

st.caption(
    "Annual trend counts include only exact parsed approval dates. "
    f"{pre_1982_records:,} filtered records carry a pre-1982 historical label; "
    f"{invalid_approval_dates:,} have an unparseable date. "
    "Neither group is assigned an invented approval year. 2026 represents "
    "a partial year."
)

# --------------------------------------------------
# 03 SPONSOR INTELLIGENCE
# --------------------------------------------------

st.markdown(
    '<div class="section-label">03 / SPONSOR INTELLIGENCE</div>',
    unsafe_allow_html=True
)

st.header("Pharmaceutical Sponsor Landscape")

left, right = st.columns([1.5, 1])

with left:
    sponsor_counts = (
        filtered[
            filtered["SponsorName"].ne("")
        ]["SponsorName"]
        .value_counts()
        .head(20)
        .sort_values()
        .rename_axis("Sponsor")
        .reset_index(name="Product Records")
    )

    fig = px.bar(
        sponsor_counts,
        x="Product Records",
        y="Sponsor",
        orientation="h",
        title="Top 20 Sponsors by Product Records",
        text="Product Records",
        color_discrete_sequence=[BLUE]
    )

    fig.update_traces(
        texttemplate="%{text:,}",
        textposition="outside",
        cliponaxis=False
    )

    st.plotly_chart(
        chart_layout(fig, 590),
        width="stretch"
    )

with right:
    st.markdown("#### Sponsor Summary")

    sponsor_summary = (
        filtered[
            filtered["SponsorName"].ne("")
        ]
        .groupby("SponsorName")
        .agg(
            Product_Records=("ProductNo", "size"),
            Application_Numbers=("ApplNo", "nunique")
        )
        .sort_values(
            "Product_Records",
            ascending=False
        )
        .head(15)
        .reset_index()
    )

    sponsor_summary.columns = [
        "Sponsor",
        "Product Records",
        "Application Numbers"
    ]

    st.dataframe(
        sponsor_summary,
        width="stretch",
        hide_index=True,
        height=540
    )

st.caption(
    "Sponsor counts describe records in this dataset, not sales, "
    "market share, revenue or overall company size."
)

# --------------------------------------------------
# 04 ORANGE BOOK AND THERAPEUTIC EQUIVALENCE
# --------------------------------------------------

st.markdown(
    '<div class="section-label">'
    '04 / ORANGE BOOK & THERAPEUTIC EQUIVALENCE'
    '</div>',
    unsafe_allow_html=True
)

st.header("Regulatory Reference Indicators")

left, right = st.columns(2)

with left:
    st.plotly_chart(
        distribution_chart(
            filtered,
            "RLD",
            "Reference Listed Drug (RLD) Status",
            "RLD Status"
        ),
        width="stretch"
    )

with right:
    st.plotly_chart(
        distribution_chart(
            filtered,
            "RS",
            "Reference Standard (RS) Status",
            "RS Status"
        ),
        width="stretch"
    )

te_data = filtered[
    filtered["TE_Code"].ne("")
]

if not te_data.empty:
    te_counts = (
        te_data["TE_Code"]
        .value_counts()
        .head(15)
        .sort_values()
        .rename_axis("TE Code")
        .reset_index(name="Product Records")
    )

    fig = px.bar(
        te_counts,
        x="Product Records",
        y="TE Code",
        orientation="h",
        title="Most Frequent Therapeutic Equivalence Codes",
        text="Product Records",
        color_discrete_sequence=[TEAL]
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    st.plotly_chart(
        chart_layout(fig, 430),
        width="stretch"
    )
else:
    st.info(
        "No Therapeutic Equivalence codes in this selection."
    )

st.caption(
    "Blank or unavailable RLD, RS and TE fields are not interpreted "
    "as negative regulatory classifications. Blank values appear "
    "as Unknown where shown in distributions."
)

# --------------------------------------------------
# 05 DATA QUALITY AND INTEGRATION
# --------------------------------------------------

st.markdown(
    '<div class="section-label">'
    '05 / DATA QUALITY & INTEGRATION'
    '</div>',
    unsafe_allow_html=True
)

st.header("Data Integrity & Source Reconciliation")

left, right = st.columns(2)

with left:
    integration = (
        filtered["OrangeBook_match"]
        .replace("", "Unknown")
        .value_counts()
        .rename_axis("Integration Status")
        .reset_index(name="Product Records")
    )

    fig = px.bar(
        integration,
        x="Integration Status",
        y="Product Records",
        title="FDA–Orange Book Match Status",
        color="Integration Status",
        color_discrete_sequence=PALETTE
    )

    st.plotly_chart(
        chart_layout(fig),
        width="stretch"
    )

with right:
    quality_columns = [
        "ApplNo",
        "ProductNo",
        "DrugName",
        "ActiveIngredient",
        "ApplType",
        "SponsorName",
        "Approval_Date",
        "TE_Code",
        "RLD",
        "RS"
    ]

    missing_rows = []

    for column in quality_columns:
        missing_count = (
            filtered[column].isna()
            | filtered[column].astype(str).str.strip().eq("")
        ).sum()

        missing_rows.append({
            "Field": column,
            "Missing Records": int(missing_count),
            "Missing Percentage": round(
                missing_count / total * 100,
                2
            ) if total else 0
        })

    completeness = pd.DataFrame(
        missing_rows
    ).sort_values(
        "Missing Percentage",
        ascending=False
    )

    fig = px.bar(
        completeness.sort_values("Missing Percentage"),
        x="Missing Percentage",
        y="Field",
        orientation="h",
        title="Field-Level Missingness (%)",
        text="Missing Percentage",
        color_discrete_sequence=[ORANGE]
    )

    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        cliponaxis=False
    )

    st.plotly_chart(
        chart_layout(fig, 390),
        width="stretch"
    )

duplicate_count = filtered.duplicated(
    subset=["ApplNo", "ProductNo"]
).sum()

q1, q2, q3, q4 = st.columns(4)

q1.metric(
    "Duplicate FDA Product Keys",
    f"{duplicate_count:,}"
)

q2.metric(
    "Unmatched FDA Records",
    f"{unmatched:,}"
)

q3.metric(
    "Database Records",
    f"{database_row_count:,}"
)

q4.metric(
    "Filtered Records",
    f"{total:,}"
)

# --------------------------------------------------
# 06 PRODUCT EXPLORER
# --------------------------------------------------

st.markdown(
    '<div class="section-label">06 / PRODUCT EXPLORER</div>',
    unsafe_allow_html=True
)

st.header("Search & Explore Product Records")

search = st.text_input(
    "Search drug, active ingredient or sponsor",
    placeholder="Type a product name, ingredient or sponsor..."
)

explorer = filtered.copy()

if search.strip():
    mask = (
        explorer["DrugName"].str.contains(
            search,
            case=False,
            na=False,
            regex=False
        )
        | explorer["ActiveIngredient"].str.contains(
            search,
            case=False,
            na=False,
            regex=False
        )
        | explorer["SponsorName"].str.contains(
            search,
            case=False,
            na=False,
            regex=False
        )
    )

    explorer = explorer[mask]

columns_to_show = [
    "ApplNo",
    "ProductNo",
    "DrugName",
    "ActiveIngredient",
    "ApplType",
    "SponsorName",
    "Form",
    "Strength_FDA",
    "Approval_Date",
    "TE_Code",
    "RLD",
    "RS",
    "OrangeBook_match"
]

columns_to_show = [
    c for c in columns_to_show
    if c in explorer.columns
]

st.caption(
    f"{len(explorer):,} matching product records"
)

st.dataframe(
    explorer[columns_to_show].head(500),
    width="stretch",
    hide_index=True,
    height=420
)

st.download_button(
    "Download all matching records (CSV)",
    data=explorer[columns_to_show].to_csv(
        index=False
    ).encode("utf-8-sig"),
    file_name="fda_pharmaceutical_product_records.csv",
    mime="text/csv"
)

st.caption(
    "The table displays up to 500 records. The CSV export includes "
    "all records matching the current filters and search."
)

# --------------------------------------------------
# 07 PROJECT DOCUMENTATION
# --------------------------------------------------

st.markdown(
    '<div class="section-label">07 / PROJECT DOCUMENTATION</div>',
    unsafe_allow_html=True
)

st.header("Sources, Methodology & Limitations")

with st.expander("Official FDA Data Sources"):
    st.markdown("""
    **Drugs@FDA Data Files**

    https://www.fda.gov/drugs/drug-approvals-and-databases/drugsfda-data-files

    **Orange Book Data Files**

    https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files

    The project integrates FDA Drugs@FDA product records with
    Orange Book product reference records.
    """)

with st.expander("Data Engineering & Integration Methodology"):
    st.markdown("""
    1. Official FDA source files are downloaded and retained in raw storage.
    2. Source files are extracted into staging directories.
    3. Python and Pandas perform parsing, normalization and data validation.
    4. Application type is derived through the FDA Applications table.
    5. ANDA is mapped to Orange Book type A; NDA is mapped to type N.
    6. Product identifiers are normalized before integration.
    7. Integrated product-level records are loaded into SQLite.
    8. SQL and Python analyses support the dashboard.
    """)

with st.expander("Analytical Limitations"):
    st.markdown("""
    - Product-record counts are not unique application counts.
    - Sponsor product counts do not represent market share or sales.
    - An unmatched Orange Book record is not automatically a data error.
    - Missing RLD, RS and TE values are not interpreted as negative.
    - Records labelled 'Approved Prior to 1982' do not provide an exact
      approval year for annual trend analysis.
    - 2026 records represent a partial year.
    - Regulatory statuses and classifications may change over time.
    """)

with st.expander("Technical Architecture"):
    st.markdown("""
    **Source layer:** FDA Drugs@FDA and Orange Book

    **Processing:** Python, Pandas and custom ETL

    **Storage:** SQLite relational database

    **Analytics:** SQL and Python

    **Visualization:** Streamlit and Plotly

    **Primary database table:** `pharmaceutical_products`

    **Database records:** 52,126

    **Database fields:** 29
    """)

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

footer1, footer2 = st.columns([3, 1])

with footer1:
    st.markdown("**FDA Pharmaceutical Intelligence**")

    st.caption(
        "End-to-End Data Engineering & Regulatory Analytics | "
        "Prepared by AYŞE ÇİĞDEM ŞEHİTOĞLU"
    )

with footer2:
    st.caption("Data retrieval: December 9, 2026")
