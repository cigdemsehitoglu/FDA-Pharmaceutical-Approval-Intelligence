from pathlib import Path
import csv
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.integration import integrate_product_records
from src.quality_report import build_etl_quality_report, write_etl_quality_report

STAGING = PROJECT_ROOT / "data" / "staging"
PROCESSED = PROJECT_ROOT / "data" / "processed"


def load_application_docs(path):
    with path.open("r", encoding="latin1", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader)
        rows = []
        corrected = 0

        for row in reader:
            if len(row) == len(header) + 1 and row[7] == "":
                row.pop(7)
                corrected += 1
            if len(row) != len(header):
                raise ValueError(f"Unexpected row width in {path.name}: {len(row)}")
            rows.append(row)

    print(f"ApplicationDocs corrected rows: {corrected}")
    return pd.DataFrame(rows, columns=header, dtype=str)


def load_table(path):
    if path.name == "ApplicationDocs.txt":
        return load_application_docs(path)

    separator = "~" if path.parent.name == "orange_book" else "\t"
    return pd.read_csv(
        path,
        sep=separator,
        dtype=str,
        encoding="latin1",
        keep_default_na=False
    )


def main():
    for path in sorted(STAGING.rglob("*.txt")):
        folder = PROCESSED / path.parent.name
        folder.mkdir(parents=True, exist_ok=True)

        dataframe = load_table(path)
        output = folder / f"{path.stem}.csv"
        dataframe.to_csv(output, index=False, encoding="utf-8-sig")
        print(f"Loaded {path.name}: {len(dataframe)} rows, {len(dataframe.columns)} columns")

    fda = PROCESSED / "drugs_at_fda"
    orange = PROCESSED / "orange_book"

    products = pd.read_csv(
        fda / "Products.csv",
        dtype=str,
        keep_default_na=False,
    )
    applications = pd.read_csv(
        fda / "Applications.csv",
        dtype=str,
        keep_default_na=False,
    )
    orange_book_products = pd.read_csv(
        orange / "products.csv",
        dtype=str,
        keep_default_na=False,
    )

    application_master, final, metrics = integrate_product_records(
        products=products,
        applications=applications,
        orange_book_products=orange_book_products,
    )

    application_master.to_csv(
        fda / "product_application_master.csv",
        index=False,
        encoding="utf-8-sig",
    )
    final.to_csv(
        PROCESSED / "pharmaceutical_product_master.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("\nETL INTEGRATION COMPLETED")
    print(f"FDA product rows: {metrics['fda_product_rows']:,}")
    print(f"Products with application match: {metrics['products_with_application_match']:,}")
    print(f"Products without application match: {metrics['products_without_application_match']:,}")
    print(f"Complete FDA–Orange Book keys: {metrics['complete_fda_orange_book_keys']:,}")
    print(f"Incomplete FDA keys held unmatched: {metrics['incomplete_fda_orange_book_keys']:,}")
    print(
        "Orange Book rows excluded for incomplete keys: "
        f"{metrics['orange_book_rows_excluded_for_incomplete_keys']:,}"
    )
    print(f"Orange Book matches: {metrics['orange_book_matched_products']:,}")
    print(f"Orange Book unmatched: {metrics['orange_book_unmatched_products']:,}")

    quality_report = build_etl_quality_report(
        products=products,
        applications=applications,
        orange_book_products=orange_book_products,
        application_master=application_master,
        product_master=final,
        integration_metrics=metrics,
        source_files={
            "drugs_at_fda_products": fda / "Products.csv",
            "drugs_at_fda_applications": fda / "Applications.csv",
            "orange_book_products": orange / "products.csv",
        },
    )
    report_path = write_etl_quality_report(
        quality_report,
        PROJECT_ROOT / "reports" / "quality" / "latest_etl_quality.json",
    )
    print(f"ETL quality report: {report_path}")
    print(f"Overall quality status: {quality_report['overall_status']}")


if __name__ == "__main__":
    main()
