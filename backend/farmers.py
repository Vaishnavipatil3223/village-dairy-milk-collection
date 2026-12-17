"""Farmer registry: Create, Read, Update, Delete."""
from datetime import date

import config
from backend import storage, validators


def _typed(row):
    row = dict(row)
    row["farmer_id"] = int(row["farmer_id"])
    return row


def get_farmers():
    rows = storage.read_csv(config.FARMERS_FILE, storage.FARMER_FIELDS)
    return sorted((_typed(r) for r in rows), key=lambda r: r["farmer_id"])


def find_farmer(farmer_id):
    for farmer in get_farmers():
        if farmer["farmer_id"] == int(farmer_id):
            return farmer
    return None


def search_farmers(text):
    """Case-insensitive search on name, village or phone."""
    text = str(text).strip().lower()
    if not text:
        return get_farmers()
    return [
        f for f in get_farmers()
        if text in f["name"].lower() or text in f["village"].lower() or text in f["phone"]
    ]


def _check_phone_unique(phone, farmers, ignore_id=None):
    for farmer in farmers:
        if farmer["phone"] == phone and farmer["farmer_id"] != ignore_id:
            raise ValueError("Another farmer already uses this phone number.")


def add_farmer(name, phone, village, milk_type):
    name = validators.validate_name(name)
    phone = validators.validate_phone(phone)
    village = validators.validate_village(village)
    milk_type = validators.validate_milk_type(milk_type)

    farmers = get_farmers()
    _check_phone_unique(phone, farmers)
    farmer = {
        "farmer_id": storage.next_id(farmers, "farmer_id"),
        "name": name, "phone": phone, "village": village,
        "milk_type": milk_type, "join_date": date.today().isoformat(),
    }
    farmers.append(farmer)
    storage.write_csv(config.FARMERS_FILE, storage.FARMER_FIELDS, farmers)
    return farmer


def update_farmer(farmer_id, name, phone, village, milk_type):
    name = validators.validate_name(name)
    phone = validators.validate_phone(phone)
    village = validators.validate_village(village)
    milk_type = validators.validate_milk_type(milk_type)

    farmers = get_farmers()
    _check_phone_unique(phone, farmers, ignore_id=int(farmer_id))
    for farmer in farmers:
        if farmer["farmer_id"] == int(farmer_id):
            farmer.update(name=name, phone=phone, village=village, milk_type=milk_type)
            storage.write_csv(config.FARMERS_FILE, storage.FARMER_FIELDS, farmers)
            return True
    return False


def delete_farmer(farmer_id):
    """Delete a farmer. Refused while milk entries exist (keeps records consistent)."""
    farmer_id = int(farmer_id)
    entries = storage.read_csv(config.COLLECTION_FILE, storage.COLLECTION_FIELDS)
    if any(int(e["farmer_id"]) == farmer_id for e in entries):
        raise ValueError("Cannot delete: this farmer has milk collection entries.")
    farmers = get_farmers()
    remaining = [f for f in farmers if f["farmer_id"] != farmer_id]
    if len(remaining) == len(farmers):
        return False
    storage.write_csv(config.FARMERS_FILE, storage.FARMER_FIELDS, remaining)
    return True
