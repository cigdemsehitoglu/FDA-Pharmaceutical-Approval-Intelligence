from pathlib import Path
import csv
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
STAGING = ROOT / "data" / "staging"
PROCESSED = ROOT / "data" / "processed"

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

        df = load_table(path)
        output = folder / f"{path.stem}.csv"
        df.to_csv(output, index=False, encoding="utf-8-sig")
        print(f"Loaded {path.name}: {len(df)} rows, {len(df.columns)} columns")

    fda = PROCESSED / "drugs_at_fda"
    orange = PROCESSED / "orange_book"

    products = pd.read_csv(fda / "Products.csv", dtype=str, keep_default_na=False)
    applications = pd.read_csv(fda / "Applications.csv", dtype=str, keep_default_na=False)
    ob_products = pd.read_csv(orange / "products.csv", dtype=str, keep_default_na=False)

    master = products.merge(
        applications,
        on="ApplNo",
        how="left",
        validate="many_to_one",
        indicator=True
    )
    master["OrangeBookType"] = master["ApplType"].map({"ANDA": "A", "NDA": "N"})
    master["OrangeBookApplNo"] = master["ApplNo"].str.strip().str.zfill(6)
    master.to_csv(fda / "product_application_master.csv", index=False, encoding="utf-8-sig")

    ob_products["Appl_No"] = ob_products["Appl_No"].str.strip().str.zfill(6)
    ob_products["Product_No"] = ob_products["Product_No"].str.strip().str.zfill(3)
    master["OrangeBookApplNo"] = master["OrangeBookApplNo"].str.strip().str.zfill(6)
    master["ProductNo"] = master["ProductNo"].str.strip().str.zfill(3)

    final = master.merge(
        ob_products,
        left_on=["OrangeBookType", "OrangeBookApplNo", "ProductNo"],
        right_on=["Appl_Type", "Appl_No", "Product_No"],
        how="left",
        validate="one_to_one",
        indicator="OrangeBook_match",
        suffixes=("_FDA", "_OB")
    )

    final.to_csv(PROCESSED / "pharmaceutical_product_master.csv", index=False, encoding="utf-8-sig")

    print("\nETL COMPLETED")
    print(f"Master rows: {len(final)}")
    print(f"Orange Book matches: {(final['OrangeBook_match'] == 'both').sum()}")
    print(f"Unmatched: {(final['OrangeBook_match'] == 'left_only').sum()}")

if __name__ == "__main__":
    main()
