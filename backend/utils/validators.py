"""Input validation and sanitization helpers."""

import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation


EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
MONTH_REGEX = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def validate_email(email):
    """Validate and normalize an email address."""
    if not email or not isinstance(email, str):
        return None
    cleaned = email.strip().lower()
    if len(cleaned) > 190 or not EMAIL_REGEX.match(cleaned):
        return None
    return cleaned


def validate_password(password):
    """Ensure password meets minimum security criteria (min 6 chars)."""
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    return True, None


def validate_positive_decimal(value, field_name="Amount", allow_zero=False):
    """Parse and validate a monetary decimal amount."""
    if value is None or value == "":
        return None, f"{field_name} is required."
    try:
        dec = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None, f"{field_name} must be a valid number."
    if allow_zero:
        if dec < Decimal("0.00"):
            return None, f"{field_name} cannot be negative."
    else:
        if dec <= Decimal("0.00"):
            return None, f"{field_name} must be greater than zero."
    if dec > Decimal("999999999.99"):
        return None, f"{field_name} exceeds maximum allowed limit."
    return dec, None


def validate_date(value, field_name="Date"):
    """Validate YYYY-MM-DD date string and return date object."""
    if not value or not isinstance(value, str):
        return None, f"{field_name} is required."
    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d").date()
        return parsed, None
    except ValueError:
        return None, f"{field_name} must be in YYYY-MM-DD format."


def validate_month(value, field_name="Month"):
    """Validate YYYY-MM month string."""
    if not value or not isinstance(value, str):
        return None, f"{field_name} is required."
    cleaned = value.strip()
    if not MONTH_REGEX.match(cleaned):
        return None, f"{field_name} must be in YYYY-MM format."
    return cleaned, None


def validate_choice(value, allowed, field_name="Value"):
    """Validate that value belongs to an allowed list."""
    if not value or not isinstance(value, str):
        return None, f"{field_name} is required."
    cleaned = value.strip()
    if cleaned not in allowed:
        return None, f"Invalid {field_name}. Allowed values: {', '.join(allowed)}."
    return cleaned, None


def validate_text(value, field_name="Text", required=True, max_len=255):
    """Validate and trim a text field."""
    if value is None:
        cleaned = ""
    elif isinstance(value, str):
        cleaned = value.strip()
    else:
        cleaned = str(value).strip()

    if required and not cleaned:
        return None, f"{field_name} is required."
    if len(cleaned) > max_len:
        return None, f"{field_name} must not exceed {max_len} characters."
    return cleaned, None


def current_month_str():
    """Return current year-month string in YYYY-MM format."""
    return date.today().strftime("%Y-%m")
