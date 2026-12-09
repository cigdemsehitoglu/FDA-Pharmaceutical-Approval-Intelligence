# FDA Pharmaceutical Approval Intelligence

**Author:** Ayse Cigdem Sehitoglu

## Project Overview

An end-to-end pharmaceutical data engineering and regulatory analytics project integrating FDA Drugs@FDA and Orange Book datasets.

## Data Integration Results

| Metric | Value |
|---|---:|
| FDA product records | 52,126 |
| Unique product keys | 52,126 |
| Duplicate keys | 0 |
| Orange Book matches | 48,988 |
| Unmatched records | 3,138 |
| Missing application types | 11 |

## Technology Stack

- Python
- Pandas
- NumPy
- Jupyter Notebook
- Matplotlib
- Seaborn
- SQL
- Git and GitHub

## Data Sources

- FDA Drugs@FDA
- FDA Orange Book

## Project Outputs

- Product-level integrated dataset
- Data quality assessment notebook
- Five analytical visualizations
- Analytical summary report

## Limitations

- Product records are not equivalent to application counts.
- Orange Book does not cover all FDA-regulated products.
- Missing matches do not automatically indicate data errors.
- Product counts do not represent market share.
- Some regulatory fields require further validation.

## Project Status

Initial ETL, data integration, validation, exploratory analysis, and visualization exports completed.

Further SQL analytics and documentation remain in development.


## SQL Analytics

The project includes eight executable SQLite queries covering:

- Product distribution by application type
- Top pharmaceutical sponsors
- Orange Book matching status
- RLD status by application type
- Therapeutic Equivalence code distribution
- Dosage form distribution
- Orange Book product type distribution
- Unmatched product records

Query results are exported as CSV files to `reports/sql_results/`.

## SQLite Database

Database: `database/pharmaceutical_intelligence.db`

Main table: `pharmaceutical_products`

Total product records: 52,126.

## Additional Project Outputs

- `sql/analysis_queries/regulatory_analysis.sql`
- `reports/sql_results/`
- `database/pharmaceutical_intelligence.db`
