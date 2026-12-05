
import argparse
import json

from pathlib import Path

import pandas as pd

from extraction import extract_invoice
from ocr_confidence import extract_ocr_confidence


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

OCR_DIR = ROOT / "data" / "interim" / "ocr_results"

IMAGE_DIR = ROOT / "data" / "raw" / "images"

OUTPUT_DIR = ROOT / "data" / "processed"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# --------------------------------------------------
# Batch invoice extraction
# --------------------------------------------------

def process_invoices(limit=None, filenames=None):

    if limit is not None and limit <= 0:
        raise ValueError("Limit must be positive.")

    # Use filenames supplied by run_pipeline.py
    if filenames is not None:

        files = [
            OCR_DIR / f"{filename}.txt"
            for filename in filenames
        ]

    else:

        # Standalone execution
        files = sorted(
            OCR_DIR.glob("*.txt")
        )

    if limit is not None:
        files = files[:limit]

    if not files:

        raise FileNotFoundError(
            "No OCR text files found."
        )

    results = []

    print("\nSTARTING INVOICE EXTRACTION")
    print("=" * 50)
    print(f"Total invoices selected: {len(files)}")

    for index, path in enumerate(files, start=1):

        filename = path.name.removesuffix(".txt")

        image_path = IMAGE_DIR / filename

        tokens = None
        spatial_error = None

        try:

            # Read previously generated OCR text
            text = path.read_text(
                encoding="utf-8"
            )

            # Extract spatial OCR coordinates
            if image_path.exists():

                try:

                    tokens = extract_ocr_confidence(
                        image_path
                    )

                except Exception as error:

                    spatial_error = str(error)

            else:

                spatial_error = (
                    "Original image not found"
                )

            # Hybrid text and spatial extraction
            invoice = extract_invoice(
                text,
                tokens=tokens
            )

            invoice["filename"] = filename

            invoice["missing_fields"] = json.dumps(
                invoice["missing_fields"]
            )

            invoice["processing_error"] = (
                spatial_error
            )

            results.append(invoice)

            print(
                f"[{index}/{len(files)}] "
                f"{filename} | "
                f"{invoice['extraction_status']} | "
                f"Missing: {invoice['missing_fields']}"
            )

            if spatial_error:

                print(
                    f"  Spatial OCR warning: "
                    f"{spatial_error}"
                )

        except Exception as error:

            results.append({
                "filename": filename,
                "extraction_status": "failed",
                "processing_error": str(error)
            })

            print(
                f"FAILED: {filename} | {error}"
            )

    # --------------------------------------------------
    # Generate structured output
    # --------------------------------------------------

    df = pd.DataFrame(results)

    columns = [
        "filename",
        "invoice_number",
        "invoice_date",
        "seller_name",
        "client_name",
        "net_amount",
        "tax_amount",
        "gross_amount",
        "extraction_status",
        "missing_fields",
        "financial_extraction_method",
        "processing_error"
    ]

    df = df.reindex(columns=columns)

    output_path = (
        OUTPUT_DIR / "extracted_invoices.csv"
    )

    df.to_csv(
        output_path,
        index=False
    )

    # --------------------------------------------------
    # Extraction summary
    # --------------------------------------------------

    total = len(df)

    complete = (
        df["extraction_status"] == "complete"
    ).sum()

    incomplete = (
        df["extraction_status"] == "incomplete"
    ).sum()

    failed = (
        df["extraction_status"] == "failed"
    ).sum()

    print("\nEXTRACTION SUMMARY")
    print("=" * 50)

    print(f"Total invoices : {total}")
    print(f"Complete       : {complete}")
    print(f"Incomplete     : {incomplete}")
    print(f"Failed         : {failed}")

    print(
        f"Completeness   : "
        f"{complete / total * 100:.2f}%"
    )

    # --------------------------------------------------
    # Field-level completeness
    # --------------------------------------------------

    print("\nFIELD COMPLETENESS")
    print("=" * 50)

    for field in columns[1:8]:

        populated = (
            df[field].notna()
            &
            df[field].astype(str).str.strip().ne("")
        )

        completeness = (
            populated.mean() * 100
        )

        print(
            f"{field:20s}: {completeness:.2f}%"
        )

    print("\nFINANCIAL EXTRACTION METHODS")
    print("=" * 50)

    print(
        df["financial_extraction_method"]
        .value_counts(dropna=False)
        .to_string()
    )

    print(
        f"\nSaved to: {output_path}"
    )

    return df


# --------------------------------------------------
# Compatibility with run_pipeline.py
# --------------------------------------------------

def run(limit=None, filenames=None):

    return process_invoices(
        limit=limit,
        filenames=filenames
    )


# --------------------------------------------------
# Standalone execution
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Batch invoice extraction"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of invoices to process"
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")

    run(
        limit=args.limit
    )
