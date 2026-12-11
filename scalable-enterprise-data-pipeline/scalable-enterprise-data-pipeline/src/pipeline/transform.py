from datetime import datetime

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y")


def parse_date(value):
    value = (value or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"unrecognised date: {value!r}")


def transform_row(row):
    """Clean and standardise a raw row. Raises ValueError on unparseable data."""
    quantity = int(str(row.get("quantity", "")).strip())
    unit_price = round(float(str(row.get("unit_price", "")).strip()), 2)
    return {
        "order_id": (row.get("order_id") or "").strip(),
        "customer_id": (row.get("customer_id") or "").strip().upper(),
        "email": (row.get("email") or "").strip().lower(),
        "country": (row.get("country") or "").strip().upper(),
        "product": (row.get("product") or "").strip().title(),
        "quantity": quantity,
        "unit_price": unit_price,
        "total_amount": round(quantity * unit_price, 2),
        "order_date": parse_date(row.get("order_date")),
    }
