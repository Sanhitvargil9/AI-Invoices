
import re
import argparse
import json

from decimal import Decimal, InvalidOperation
from datetime import datetime
from pathlib import Path

from config import OCR


ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "data" / "raw" / "images"

CURRENCY = r"[$\u20ac\u00a3\u20b9]"

AMOUNT = (
    r"[-+]?(?:"
    r"\d{1,3}(?:[ ,.\u00a0]\d{3})+"
    r"|\d+"
    r")(?:[.,]\d{2})?"
)

DATE_PATTERN = (
    r"\b(?:"
    r"\d{1,2}[/.-]\d{1,2}[/.-]\d{4}"
    r"|\d{4}[/.-]\d{1,2}[/.-]\d{1,2}"
    r")\b"
)


def normalize_amount(value):

    if value is None or "%" in str(value):
        return None

    value = re.sub(
        r"[$\u20ac\u00a3\u20b9\s]",
        "",
        str(value)
    )

    if "," in value and "." in value:

        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "")
            value = value.replace(",", ".")

        else:
            value = value.replace(",", "")

    elif "," in value:

        if re.fullmatch(
            r"[-+]?\d{1,3}(,\d{3})+",
            value
        ):
            value = value.replace(",", "")

        else:
            value = value.replace(",", ".")

    try:

        amount = Decimal(value)

        return amount if amount.is_finite() else None

    except InvalidOperation:
        return None


def match(pattern, text):

    result = re.search(
        pattern,
        text,
        re.I | re.M
    )

    return result.group(1).strip() if result else None


# --------------------------------------------------
# Invoice number
# --------------------------------------------------

def extract_invoice_number(text):

    return match(
        r"invoice\s*(?:no\.?|number|#|nr\.?)"
        r"\s*[:#]?\s*([A-Z0-9][A-Z0-9/-]*)",
        text
    )


# --------------------------------------------------
# Date extraction
# --------------------------------------------------

def parse_date(value):

    formats = [
        "%m/%d/%Y",
        "%m-%d-%Y",
        "%m.%d.%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%d.%m"
    ]

    for fmt in formats:

        try:

            return datetime.strptime(
                value, fmt
            ).date().isoformat()

        except (ValueError, TypeError):
            continue

    return None


def extract_invoice_date(text):

    # Priority 1: Date immediately after its label

    labeled = re.search(
        rf"(?:date of issue|invoice date|date)"
        rf"[ \t]*:?[ \t]*({DATE_PATTERN})",
        text,
        re.I
    )

    if labeled:

        parsed = parse_date(labeled.group(1))

        if parsed:
            return parsed

    # Priority 2: Unique date anywhere in OCR text

    candidates = re.findall(
        DATE_PATTERN,
        text
    )

    valid_dates = set()

    for candidate in candidates:

        parsed = parse_date(candidate)

        if parsed:
            valid_dates.add(parsed)

    if len(valid_dates) == 1:
        return valid_dates.pop()

    # Multiple dates are ambiguous.

    return None


# --------------------------------------------------
# Seller and client extraction
# --------------------------------------------------

def valid_party_name(name):

    if not name:
        return False

    name = str(name).strip()

    if len(name) < 2 or len(name) > 150:
        return False

    if not re.search(r"[A-Za-z]", name):
        return False

    invalid_patterns = [
        r"\b(?:seller|client|buyer|vendor|supplier)\s*:",
        r"\btax\s*id\b",
        r"\biban\b",
        r"\binvoice\b",
        r"\bdate of issue\b",
        r"\bnet\s+(?:price|worth|amount)\b",
        r"\bgross\s+(?:worth|amount)\b",
        r"\bvat\b",
        r"\bsummary\b",
        r"^items\b",
        r"^total\b",
        r"^qty\b",
        r"^description\b",
        r"^\d",
        r"\$",
        r"%"
    ]

    return not any(
        re.search(pattern, name, re.I)
        for pattern in invalid_patterns
    )


def party(text, label):

    lines = text.splitlines()

    for index, line in enumerate(lines):

        result = re.match(
            rf"^\s*(?:{label})\s*:\s*(.*)$",
            line,
            re.I
        )

        if not result:
            continue

        name = result.group(1).strip()

        if not name:

            name = next(
                (
                    value.strip()
                    for value in lines[index + 1:index + 5]
                    if value.strip()
                ),
                ""
            )

        if valid_party_name(name):
            return name

    return None


def spatial_parties(tokens):
    """
    Extract company names using OCR word positions.
    """

    if tokens is None or tokens.empty:
        return {}

    required = {
        "text", "left", "top",
        "width", "height"
    }

    if not required.issubset(tokens.columns):
        return {}

    words = tokens.copy()

    words["text"] = words["text"].astype(str)

    words = words[
        words["text"].str.strip().ne("")
    ].copy()

    words["center_x"] = (
        words["left"] + words["width"] / 2
    )

    words["center_y"] = (
        words["top"] + words["height"] / 2
    )

    normalized = (
        words["text"]
        .str.lower()
        .str.strip(" :.")
    )

    seller_labels = words[
        normalized.isin(
            ["seller", "vendor", "supplier"]
        )
    ].sort_values("top")

    client_labels = words[
        normalized.isin(
            ["client", "buyer", "customer"]
        )
    ].sort_values("top")

    if seller_labels.empty or client_labels.empty:
        return {}

    seller = seller_labels.iloc[0]
    client = client_labels.iloc[0]

    # This method expects side-by-side party blocks.

    if client["left"] <= seller["left"]:
        return {}

    typical_height = max(
        float(words["height"].median()),
        1.0
    )

    if abs(
        seller["top"] - client["top"]
    ) > typical_height * 3:
        return {}

    boundary = (
        float(client["left"]) - typical_height
    )

    def extract_name(anchor, side):

        anchor_bottom = (
            anchor["top"] + anchor["height"]
        )

        candidates = words[
            (
                words["center_y"]
                > anchor_bottom
            )
            &
            (
                words["center_y"]
                < anchor_bottom + typical_height * 7
            )
        ].copy()

        if side == "left":

            candidates = candidates[
                candidates["center_x"] < boundary
            ]

        else:

            candidates = candidates[
                candidates["center_x"] >= boundary
            ]

        if candidates.empty:
            return None

        candidates = candidates.sort_values(
            ["center_y", "left"]
        )

        first_y = candidates.iloc[0]["center_y"]

        name_line = candidates[
            (
                candidates["center_y"] - first_y
            ).abs() <= typical_height * 0.6
        ].sort_values("left")

        name = " ".join(
            name_line["text"].tolist()
        ).strip()

        return name if valid_party_name(name) else None

    return {
        "seller_name": extract_name(seller, "left"),
        "client_name": extract_name(client, "right")
    }


# --------------------------------------------------
# Financial extraction
# --------------------------------------------------

def reconciles(values):

    if len(values) != 3:
        return False

    if any(value is None for value in values):
        return False

    net, tax, gross = values

    return (
        min(values) >= 0
        and abs(net + tax - gross)
        <= Decimal("0.02")
    )


def extract_financial_fields(text):

    parts = re.split(
        r"^\s*SUMMARY\s*:?\s*$",
        text,
        flags=re.I | re.M
    )

    summary = parts[-1]

    # Priority 1:
    # Explicit currency-prefixed amounts in SUMMARY.
    #
    # Supports both horizontal and vertically
    # displaced invoice totals.

    currency_matches = re.findall(
        rf"{CURRENCY}[ \t]*({AMOUNT})",
        summary
    )

    candidates = [
        normalize_amount(value)
        for value in currency_matches
    ]

    if (
        len(parts) > 1
        and len(candidates) == 3
        and reconciles(candidates)
    ):

        return (
            candidates,
            "currency_summary_reconciled"
        )

    # Priority 2:
    # Explicit financial labels.

    labels = [
        r"subtotal|sub total|net worth|net amount",
        r"tax|vat|tax amount|total tax",
        r"total|grand total|gross worth|gross amount|amount due"
    ]

    values = []

    for label in labels:

        found = re.findall(
            rf"^[ \t]*(?:{label})"
            rf"[ \t]*:?[ \t]*"
            rf"(?:{CURRENCY}[ \t]*)?"
            rf"({AMOUNT})[ \t]*$",
            summary,
            re.I | re.M
        )

        values.append(
            normalize_amount(found[-1])
            if found else None
        )

    if reconciles(values):

        return (
            values,
            "label_based_reconciled"
        )

    # Preserve unresolved financial values for review.
    # Do not invent missing amounts.

    return (
        values,
        "unresolved_financial_summary"
    )


# --------------------------------------------------
# Main extraction function
# --------------------------------------------------

def extract_invoice(text, tokens=None):

    text = (
        text.replace("\r", "")
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
    )

    number = extract_invoice_number(text)
    invoice_date = extract_invoice_date(text)

    seller = party(
        text,
        "seller|vendor|supplier"
    )

    client = party(
        text,
        "client|buyer|customer"
    )

    # Spatial OCR is preferred when it can
    # identify the side-by-side company names.

    spatial = spatial_parties(tokens)

    if spatial.get("seller_name"):
        seller = spatial["seller_name"]

    if spatial.get("client_name"):
        client = spatial["client_name"]

    values, method = extract_financial_fields(
        text
    )

    result = {
        "invoice_number": number,
        "invoice_date": invoice_date,
        "seller_name": seller,
        "client_name": client,
        "net_amount": values[0],
        "tax_amount": values[1],
        "gross_amount": values[2]
    }

    missing = [
        key
        for key, value in result.items()
        if value is None
    ]

    result.update({
        "missing_fields": missing,
        "extraction_status": (
            "incomplete" if missing else "complete"
        ),
        "financial_extraction_method": method
    })

    return result


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--file",
        required=True
    )

    args = parser.parse_args()

    text_path = OCR / args.file

    text = text_path.read_text(
        encoding="utf-8"
    )

    image_path = IMAGES / args.file.removesuffix(
        ".txt"
    )

    tokens = None

    if image_path.exists():

        from ocr_confidence import extract_ocr_confidence

        tokens = extract_ocr_confidence(
            image_path
        )

    result = extract_invoice(
        text,
        tokens=tokens
    )

    print(
        json.dumps(
            result,
            default=str,
            indent=2
        )
    )
