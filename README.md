# FDA Pharmaceutical Approval Intelligence

**End-to-End Data Engineering & Regulatory Analytics**

**Author:** Ayse Cigdem Sehitoglu

**Data retrieval date:** December 9, 2026

---

## 1. Project Overview

FDA Pharmaceutical Approval Intelligence is an end-to-end data engineering and regulatory analytics project integrating product-level records from the FDA Drugs@FDA database with product information from the FDA Orange Book.

The project transforms regulatory source files into a structured product-level dataset and provides analytical outputs through Python, SQL, Jupyter Notebook, and an interactive Streamlit dashboard.

The analysis explores pharmaceutical product records, application types, sponsor distribution, approval dates, Reference Listed Drug (RLD) status, Reference Standard (RS) status, and Therapeutic Equivalence (TE) codes.

## 2. Project Objectives

- Integrate FDA Drugs@FDA and Orange Book product-level datasets.
- Build a reproducible data preparation and integration pipeline.
- Standardize application and product identifiers before matching.
- Assess data quality, uniqueness, and integration completeness.
- Explore regulatory product characteristics using Python and SQL.
- Present key indicators through an interactive dashboard.

## 3. Data Sources

The project uses two FDA regulatory datasets:

- **Drugs@FDA:** Product and application information.
- **Orange Book:** Approved drug product information, including relevant regulatory indicators.

The integration maps FDA application types to Orange Book application types:

| FDA Application Type | Orange Book Mapping |
|---|---|
| ANDA | A |
| NDA | N |
| BLA | No mapping in the implemented integration |

The matching process uses standardized application numbers and product numbers.

## 4. Data Engineering Pipeline

The ETL workflow is implemented in `src/run_etl.py`.

### Extraction and transformation

- Reads staged FDA and Orange Book source files.
- Handles tab-delimited and tilde-delimited input formats.
- Loads source fields as strings to preserve identifier formats.
- Applies a specific row-width correction for `ApplicationDocs.txt`.
- Exports transformed source tables as UTF-8 CSV files.
- Standardizes application and product identifiers using trimming and zero-padding.
- Maps NDA and ANDA application types to Orange Book application types.

### Data integration

The pipeline performs two principal joins:

1. FDA product records are joined with FDA application records using `ApplNo`.
2. The resulting product-level records are joined with Orange Book product records using application type, application number, and product number.

Pandas merge validation is used to enforce the expected join relationships.

### Main ETL output

`data/processed/pharmaceutical_product_master.csv`

The ETL script also exports intermediate processed tables under `data/processed/`.

## 5. Data Quality & Integration Results

The integrated dataset contains **52,126 FDA product records**.

| Metric | Result |
|---|---:|
| FDA product records | 52,126 |
| Unique FDA product keys | 52,126 |
| Duplicate product keys | 0 |
| Orange Book matched records | 48,988 |
| Orange Book unmatched records | 3,138 |
| Orange Book match rate | 93.98% |
| Missing application types | 11 |

### Application type distribution

| Application Type | Product Records |
|---|---:|
| ANDA | 39,769 |
| NDA | 11,498 |
| BLA | 848 |
| Missing | 11 |

### Additional regulatory indicators

| Indicator | Records |
|---|---:|
| RLD marked Yes | 7,865 |
| RS marked Yes | 4,524 |
| Records with TE codes | 22,061 |
| Records with parsed approval years | 43,115 |
| Records labelled Approved Prior to 1982 | 5,873 |

These figures represent product-level records, not unique applications.

## 6. SQL Analytics

Eight SQL analyses are implemented in:

`sql/analysis_queries/regulatory_analysis.sql`

The queries cover:

1. Product records by application type.
2. Top 20 pharmaceutical sponsors.
3. Orange Book matching status.
4. RLD status by application type.
5. Therapeutic Equivalence code distribution.
6. Product records by dosage form.
7. Product records by Orange Book type.
8. Unmatched Orange Book product records.

Query results are exported as CSV files under `reports/sql_results/`.

## 7. Interactive Dashboard

The interactive dashboard is deployed and publicly accessible:

**Live Dashboard:** https://fda-pharmaceutical-intelligence.streamlit.app/

**Application source code:** `dashboard/app.py`

The dashboard provides:

- Product record and integration KPIs.
- Application type, sponsor, approval year, and integration status filters.
- Annual approval trend analysis.
- Application type and dosage form distributions.
- Sponsor landscape analysis.
- RLD, RS, and TE code indicators.
- Data quality and matching status analysis.
- Searchable product-level data explorer.
- CSV export for filtered records.

Plotly is used for interactive visualizations.

### Dashboard Preview

The following screenshots showcase the interactive dashboard and its key analytical features.

#### 1. Dashboard Overview

![Dashboard Overview](reports/dashboard_preview/dashboard_overview.png)

#### 2. Analytical Visualizations

![Application Type Analysis](reports/dashboard_preview/dashboard_analytics_1.png)

![Pharmaceutical Sponsor Analysis](reports/dashboard_preview/dashboard_analytics_2.png)

#### 3. Product Explorer

![Product Explorer](reports/dashboard_preview/dashboard_product_explorer.png)

#### 4. Data Quality and Limitations

![Data Quality and Limitations](reports/dashboard_preview/dashboard_data_quality_and_limitations.png)

### Running the Dashboard Locally

Run the application using:

```bash
py -m streamlit run dashboard/app.py
```

The dashboard reads the SQLite database at:

`database/pharmaceutical_intelligence.db`

## 8. Analytical Outputs

### Visualizations

Five analytical figures are available in `reports/figures/`:

- `annual_approval_trend.png`
- `application_type_distribution.png`
- `rld_status_by_application_type.png`
- `therapeutic_equivalence_codes.png`
- `top_20_pharmaceutical_sponsors.png`

### Reports and database

- `reports/analytical_summary.md` — analytical findings and limitations.
- `reports/sql_results/` — eight SQL query result files.
- `database/pharmaceutical_intelligence.db` — SQLite database used by the dashboard.

## 9. Technology Stack

| Area | Technologies |
|---|---|
| Programming | Python |
| Data manipulation | Pandas, NumPy |
| Data visualization | Matplotlib, Seaborn, Plotly |
| Interactive dashboard | Streamlit |
| Database | SQLite |
| Query language | SQL |
| Analysis environment | Jupyter Notebook |
| Version control | Git, GitHub |

## 10. Project Structure

```text
FDA-Pharmaceutical-Approval-Intelligence/
│
├── dashboard/
│   ├── app.py
│   └── utils/
│       └── data.py
│
├── data/
│   ├── raw/
│   ├── staging/
│   └── processed/
│
├── database/
│   └── pharmaceutical_intelligence.db
│
├── notebooks/
│   └── 01_fda_orange_book_data_quality_assessment_12.09.2026.ipynb
│
├── reports/
│   ├── analytical_summary.md
│   ├── dashboard_preview/
│   │   ├── dashboard_overview.png
│   │   ├── dashboard_analytics_1.png
│   │   ├── dashboard_analytics_2.png
│   │   ├── dashboard_product_explorer.png
│   │   └── dashboard_data_quality_and_limitations.png
│   ├── figures/
│   └── sql_results/
│
├── sql/
│   └── analysis_queries/
│       └── regulatory_analysis.sql
│
├── src/
│   └── run_etl.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

## 11. Installation & Usage

### Prerequisites

- Python installed on your system.
- Git.
- FDA source files for reproducing the ETL workflow.

### Install dependencies

Clone the repository and move into the project directory:

```bash
git clone https://github.com/cigdemsehitoglu/FDA-Pharmaceutical-Approval-Intelligence.git
cd FDA-Pharmaceutical-Approval-Intelligence
```

Install the pinned dependencies:

```bash
py -m pip install -r requirements.txt
```

### Run the ETL pipeline

Place the required source text files in the expected subdirectories under `data/staging/`, then execute:

```bash
py src/run_etl.py
```

The pipeline writes transformed CSV files under `data/processed/`.

### Build or refresh the SQLite database

After the ETL step has produced `data/processed/pharmaceutical_product_master.csv`,
build the dashboard database with:

```bash
py src/build_database.py
```

The command writes `database/pharmaceutical_intelligence.db` by default. It
checks the dashboard's required columns, complete and unique FDA product keys,
and Orange Book match-status values before creating the database. The build is
verified with a row-count check and SQLite integrity check before it replaces
the existing database. Source filename, SHA-256 digest, row count, schema
version, and build timestamp are retained in `pipeline_metadata`.

Custom paths can be supplied explicitly:

```bash
py src/build_database.py --source path/to/product_master.csv --database path/to/output.sqlite
```

### Run the dashboard

From the project root:

```bash
py -m streamlit run dashboard/app.py
```

### Explore the notebook

```bash
py -m notebook
```

Open:

`notebooks/01_fda_orange_book_data_quality_assessment_12.09.2026.ipynb`

The repository includes a prepared SQLite database for dashboard use. Reproducing the complete workflow may require obtaining the original FDA source files separately.

## 12. Limitations & Interpretation

- Orange Book does not cover every FDA-regulated product category.
- BLA records do not have an Orange Book application-type mapping in this implementation.
- Unmatched records are not automatically data errors.
- Missing Orange Book attributes must not be interpreted as negative regulatory statuses.
- Product record counts are not equivalent to unique application counts.
- Sponsor record counts do not represent sales, prescriptions, or market share.
- Sponsor names may contain spelling or naming variations.
- The latest approval year may represent an incomplete reporting period.
- Records labelled "Approved Prior to Jan 1, 1982" are excluded from exact approval-year trend analysis.
- Approval dates are classified as exact dates, pre-1982 historical labels, missing values, or invalid values; only exact dates contribute to annual trends.
- ReferenceDrug code meanings have not been independently validated and are not interpreted as original-versus-generic classifications.

## 13. Project Status

Completed components:

- FDA source data preparation.
- Product and application integration.
- Orange Book product-level matching.
- Data quality assessment.
- Exploratory data analysis.
- Eight SQL analytical queries and result exports.
- Five analytical visualizations.
- SQLite database preparation.
- Interactive Streamlit dashboard.

Further improvements may include automated data refresh, expanded regulatory validation, and additional analytical monitoring.

---

**Author:** Ayse Cigdem Sehitoglu

**Educational Background:** Pharmacy | Web Design & Development

**Technical Focus:** Backend Development | Data Engineering | Regulatory Analytics

A pharmacy-trained professional with completed education in Web Design & Development, combining pharmaceutical domain knowledge with technical skills in software development and data analytics. Currently expanding expertise in backend development and data-driven solutions, with a focus on pharmaceutical and regulatory intelligence.

**Project:** FDA Pharmaceutical Approval Intelligence

## ETL Quality and Lineage Report

Each successful ETL integration writes a machine-readable JSON report to
reports/quality/latest_etl_quality.json. It records source row counts,
application and Orange Book match counts, complete/incomplete product keys,
application-type and match-status distributions, validation checks, and
SHA-256 checksums for the three integrated FDA source files.

The report is written atomically so a failed serialization cannot replace
the previous successful report. Its PASS or REVIEW status summarizes the
explicit row-count, key-uniqueness, match-status, and reconciliation checks;
it is not a regulatory approval or clinical equivalence assessment.
