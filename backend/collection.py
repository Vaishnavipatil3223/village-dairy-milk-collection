"""Daily milk collection entries: record, view, edit, delete."""
import config
from backend import farmers as farmer_module
from backend import pricing, storage, validators


def _typed(row):
    return {
        "entry_id": int(row["entry_id"]),
        "farmer_id": int(row["farmer_id"]),
        "date": row["date"],
        "shift": row["shift"],
        "litres": float(row["litres"]),
        "fat": float(row["fat"]),
        "snf": float(row["snf"]),
        "rate_per_litre": float(row["rate_per_litre"]),
        "amount": float(row["amount"]),
        "quality": row["quality"],
    }


def iter_entries():
    """Generator: yields one typed entry at a time (uses `yield`)."""
    for row in storage.read_csv(config.COLLECTION_FILE, storage.COLLECTION_FIELDS):
        yield _typed(row)


def get_entries(start=None, end=None, farmer_id=None, shift=None):
    """Return entries filtered by date range (ISO strings), farmer and shift."""
    start = str(start) if start else None
    end = str(end) if end else None
    results = [
        e for e in iter_entries()
        if (start is None or e["date"] >= start)
        and (end is None or e["date"] <= end)
        and (farmer_id is None or e["farmer_id"] == int(farmer_id))
        and (shift is None or e["shift"] == shift)
    ]
    results.sort(key=lambda e: (e["date"], config.SHIFTS.index(e["shift"]), e["farmer_id"]))
    return results


def _save_all(entries):
    storage.write_csv(config.COLLECTION_FILE, storage.COLLECTION_FIELDS, entries)


def add_entry(farmer_id, entry_date, shift, litres, fat, snf):
    farmer = farmer_module.find_farmer(farmer_id)
    if farmer is None:
        raise ValueError("Farmer not found.")
    entry_date = validators.validate_date(entry_date)
    shift = validators.validate_shift(shift)
    litres = validators.validate_litres(litres)
    fat = validators.validate_fat(fat)
    snf = validators.validate_snf(snf)

    entries = list(iter_entries())
    for e in entries:
        if e["farmer_id"] == farmer["farmer_id"] and e["date"] == entry_date and e["shift"] == shift:
            raise ValueError("An entry for this farmer, date and shift already exists.")

    rate, quality = pricing.calculate_rate(farmer["milk_type"], fat, snf)
    entry = {
        "entry_id": storage.next_id(entries, "entry_id"),
        "farmer_id": farmer["farmer_id"], "date": entry_date, "shift": shift,
        "litres": litres, "fat": fat, "snf": snf,
        "rate_per_litre": rate, "amount": pricing.calculate_amount(litres, rate),
        "quality": quality,
    }
    entries.append(entry)
    _save_all(entries)
    return entry


def update_entry(entry_id, litres, fat, snf):
    """Correct litres/fat/SNF of an entry; rate and amount are recalculated."""
    litres = validators.validate_litres(litres)
    fat = validators.validate_fat(fat)
    snf = validators.validate_snf(snf)
    entries = list(iter_entries())
    for e in entries:
        if e["entry_id"] == int(entry_id):
            farmer = farmer_module.find_farmer(e["farmer_id"])
            rate, quality = pricing.calculate_rate(farmer["milk_type"], fat, snf)
            e.update(litres=litres, fat=fat, snf=snf, rate_per_litre=rate,
                     amount=pricing.calculate_amount(litres, rate), quality=quality)
            _save_all(entries)
            return True
    return False


def delete_entry(entry_id):
    entries = list(iter_entries())
    remaining = [e for e in entries if e["entry_id"] != int(entry_id)]
    if len(remaining) == len(entries):
        return False
    _save_all(remaining)
    return True


def latest_entry_date():
    """Most recent date that has entries, or None."""
    dates = [e["date"] for e in iter_entries()]
    return max(dates) if dates else None
