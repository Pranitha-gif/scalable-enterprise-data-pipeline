import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REQUIRED = ("order_id", "customer_id", "product", "country", "order_date")


def validate_record(rec):
    """Return a list of rule violations (empty list means the record is valid)."""
    errors = []
    for field in REQUIRED:
        if not rec.get(field):
            errors.append(f"missing {field}")
    if rec["quantity"] <= 0:
        errors.append("quantity must be > 0")
    if rec["unit_price"] < 0:
        errors.append("unit_price must be >= 0")
    if rec["email"] and not EMAIL_RE.match(rec["email"]):
        errors.append("invalid email")
    if rec["country"] and len(rec["country"]) != 2:
        errors.append("country must be 2-letter code")
    return errors
