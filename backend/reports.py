"""Fortnightly payments, statements and summary reports."""
import calendar
from datetime import date

import config
from backend import collection
from backend import farmers as farmer_module


def get_fortnight(any_date):
    """Return (start_iso, end_iso, label) of the fortnight containing any_date.
    1st fortnight = day 1-15, 2nd fortnight = day 16 to month end."""
    if isinstance(any_date, str):
        any_date = date.fromisoformat(any_date)
    last_day = calendar.monthrange(any_date.year, any_date.month)[1]
    if any_date.day <= 15:
        start, end = any_date.replace(day=1), any_date.replace(day=15)
    else:
        start, end = any_date.replace(day=16), any_date.replace(day=last_day)
    return start.isoformat(), end.isoformat(), f"{start.isoformat()} to {end.isoformat()}"


def summarise_entries(entries):
    """Totals for a list of entries. Fat/SNF/rate are weighted by litres."""
    litres = sum(e["litres"] for e in entries)
    amount = round(sum(e["amount"] for e in entries), 2)
    if litres == 0:
        return {"total_litres": 0.0, "avg_fat": 0.0, "avg_snf": 0.0,
                "avg_rate": 0.0, "gross_amount": 0.0, "low_quality_entries": 0}
    return {
        "total_litres": round(litres, 2),
        "avg_fat": round(sum(e["litres"] * e["fat"] for e in entries) / litres, 2),
        "avg_snf": round(sum(e["litres"] * e["snf"] for e in entries) / litres, 2),
        "avg_rate": round(amount / litres, 2),
        "gross_amount": amount,
        "low_quality_entries": len([e for e in entries if e["quality"] == "LOW"]),
    }


def period_statements(start, end):
    """One summary row per farmer who delivered milk in the period."""
    entries = collection.get_entries(start, end)
    rows = []
    for farmer in farmer_module.get_farmers():
        mine = [e for e in entries if e["farmer_id"] == farmer["farmer_id"]]
        if not mine:
            continue
        row = {"farmer_id": farmer["farmer_id"], "name": farmer["name"],
               "village": farmer["village"], "milk_type": farmer["milk_type"],
               "entries": len(mine)}
        row.update(summarise_entries(mine))
        rows.append(row)
    return rows


def net_payable(gross, deduction):
    """Gross amount minus a deduction (cattle feed, advance ...). Never below zero."""
    if deduction < 0:
        raise ValueError("Deduction cannot be negative.")
    return round(max(gross - deduction, 0.0), 2)


def top_suppliers(start, end, limit=5):
    rows = period_statements(start, end)
    return sorted(rows, key=lambda r: r["total_litres"], reverse=True)[:limit]


def quality_alerts(start, end):
    """Entries with LOW quality, with the farmer name added."""
    names = {f["farmer_id"]: f["name"] for f in farmer_module.get_farmers()}
    return [dict(e, name=names.get(e["farmer_id"], "?"))
            for e in collection.get_entries(start, end) if e["quality"] == "LOW"]


def daily_totals(start, end):
    """Litres and amount collected per day."""
    totals = {}
    for e in collection.get_entries(start, end):
        day = totals.setdefault(e["date"], {"date": e["date"], "litres": 0.0, "amount": 0.0})
        day["litres"] = round(day["litres"] + e["litres"], 2)
        day["amount"] = round(day["amount"] + e["amount"], 2)
    return [totals[d] for d in sorted(totals)]


def shift_split(day):
    """Litres per shift for one day."""
    result = {shift: 0.0 for shift in config.SHIFTS}
    for e in collection.get_entries(day, day):
        result[e["shift"]] = round(result[e["shift"]] + e["litres"], 2)
    return result


def payment_slip_text(farmer, start, end, deduction=0.0):
    """Plain-text payment slip for one farmer (used for download)."""
    entries = collection.get_entries(start, end, farmer_id=farmer["farmer_id"])
    s = summarise_entries(entries)
    net = net_payable(s["gross_amount"], deduction)
    line = "=" * 58
    out = [line, config.CENTRE_NAME.center(58), "PAYMENT SLIP".center(58), line,
           f"Period : {start} to {end}",
           f"Farmer : {farmer['name']} (ID {farmer['farmer_id']})",
           f"Village: {farmer['village']}    Milk type: {farmer['milk_type']}",
           "-" * 58,
           f"{'DATE':<12}{'SHIFT':<9}{'LITRES':>7}{'FAT':>6}{'SNF':>6}{'RATE':>8}{'AMOUNT':>10}",
           "-" * 58]
    for e in entries:
        out.append(f"{e['date']:<12}{e['shift']:<9}{e['litres']:>7.1f}{e['fat']:>6.1f}"
                   f"{e['snf']:>6.1f}{e['rate_per_litre']:>8.2f}{e['amount']:>10.2f}")
    out += ["-" * 58,
            f"Total litres      : {s['total_litres']:.2f}",
            f"Average fat / SNF : {s['avg_fat']:.2f} / {s['avg_snf']:.2f}",
            f"Gross amount      : Rs. {s['gross_amount']:.2f}",
            f"Deduction         : Rs. {deduction:.2f}",
            f"NET PAYABLE       : Rs. {net:.2f}", line]
    return "\n".join(out)
