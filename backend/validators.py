"""Input validation. Each function returns the cleaned value or raises ValueError."""
from datetime import date, datetime

import config


def validate_name(name):
    name = str(name).strip()
    if len(name) < 2:
        raise ValueError("Name must have at least 2 characters.")
    if "," in name:
        raise ValueError("Name must not contain a comma.")
    return name


def validate_phone(phone):
    phone = str(phone).strip()
    if not phone.isdigit() or len(phone) != 10:
        raise ValueError("Phone number must be exactly 10 digits.")
    return phone


def validate_village(village):
    village = str(village).strip()
    if not village:
        raise ValueError("Village is required.")
    return village


def validate_milk_type(milk_type):
    milk_type = str(milk_type).strip().upper()
    if milk_type not in config.MILK_RULES:
        raise ValueError("Milk type must be one of: " + ", ".join(config.MILK_RULES))
    return milk_type


def validate_shift(shift):
    shift = str(shift).strip().upper()
    if shift not in config.SHIFTS:
        raise ValueError("Shift must be MORNING or EVENING.")
    return shift


def validate_litres(litres):
    try:
        litres = float(litres)
    except (TypeError, ValueError):
        raise ValueError("Litres must be a number.")
    if litres <= 0 or litres > config.MAX_LITRES_PER_ENTRY:
        raise ValueError(f"Litres must be between 0 and {config.MAX_LITRES_PER_ENTRY:g}.")
    return round(litres, 2)


def _validate_range(value, label, limits):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.")
    low, high = limits
    if not low <= value <= high:
        raise ValueError(f"{label} must be between {low:g} and {high:g}.")
    return round(value, 2)


def validate_fat(fat):
    return _validate_range(fat, "Fat %", config.FAT_RANGE)


def validate_snf(snf):
    return _validate_range(snf, "SNF %", config.SNF_RANGE)


def validate_date(value):
    """Accept a date object or 'YYYY-MM-DD'. Future dates are not allowed."""
    if isinstance(value, datetime):
        value = value.date()
    if not isinstance(value, date):
        try:
            value = datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format.")
    if value > date.today():
        raise ValueError("Date cannot be in the future.")
    return value.isoformat()
