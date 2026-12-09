# FDA Pharmaceutical Approval Intelligence
## Data Quality Assessment & Exploratory Analysis

**Author:** AYŞE ÇİĞDEM ŞEHİTOĞLU  
**Data retrieval date:** December 9, 2026

### 1. Project Overview

This project integrates FDA Drugs@FDA product and application records
with FDA Orange Book product information to create a structured
pharmaceutical product dataset.

The analysis focuses on product records, application types,
sponsor distribution, approval dates, Reference Listed Drug (RLD)
status, Reference Standard (RS) status, and Therapeutic Equivalence (TE) codes.

### 2. Dataset and Integration Results

| Metric | Result |
|---|---:|
| FDA product records | 52,126 |
| Unique FDA product keys | 52,126 |
| Duplicate FDA product keys | 0 |
| Orange Book matched records | 48,988 |
| Orange Book unmatched records | 3,138 |

### 3. Application Type Distribution

| Application Type | Product Records |
|---|---:|
| ANDA | 39,769 |
| NDA | 11,498 |
| BLA | 848 |
| Missing | 11 |

### 4. Regulatory Data Indicators

| Indicator | Records |
|---|---:|
| RLD marked Yes | 7,865 |
| RS marked Yes | 4,524 |
| Records with TE codes | 22,061 |
| Records with parsed approval years | 43,115 |
| Records labelled Approved Prior to 1982 | 5,873 |

### 5. Key Findings

- The integrated dataset contains 52,126 FDA product records.
- FDA product keys are unique across the dataset; no duplicate
  (ApplNo, ProductNo) combinations were detected.
- 48,988 records matched to Orange Book
  product records using normalized application and product identifiers.
- Application types include ANDA, NDA, and BLA records.
- 11 product records have no application type
  available in the joined Applications table.
- Approval-year analysis excludes records labelled
  "Approved Prior to Jan 1, 1982" because they do not provide an exact year.

### 6. Data Integration Logic

FDA application types were mapped to Orange Book application types:
- ANDA → A
- NDA → N
- BLA → no Orange Book application-type mapping

The integration used application number and product number as
the matching identifiers after standardizing their formats.

### 7. Limitations

- Orange Book does not cover all FDA-regulated product categories;
  unmatched records are not automatically data errors.
- BLA products are outside the ANDA/NDA Orange Book mapping used here.
- Missing Orange Book attributes must not be interpreted as negative
  regulatory statuses.
- Product-record counts are not equivalent to application counts,
  prescriptions, sales, or market share.
- Sponsor names may contain spelling or naming variations.
- The latest approval year may represent an incomplete reporting period.
- ReferenceDrug code meanings have not been independently validated
  and are not interpreted as original-versus-generic classifications.

### 8. Output Files

Visualizations are available in `reports/figures/`:
- application_type_distribution.png
- annual_approval_trend.png
- top_20_pharmaceutical_sponsors.png
- therapeutic_equivalence_codes.png
- rld_status_by_application_type.png

### 9. Project Status

The initial ETL pipeline, product-level integration,
data quality checks, exploratory analysis, and visualization exports
have been completed. Further regulatory analysis and documentation
remain separate project stages.
