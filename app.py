"""Streamlit front end: Village Dairy Milk Collection & Payment Calculator."""
from datetime import date

import pandas as pd
import streamlit as st

import config
from backend import collection, pricing, reports, storage
from backend import farmers as farmer_module

storage.ensure_data_files()

st.set_page_config(page_title="Dairy Collection Centre", page_icon="🥛", layout="wide")
st.title("🥛 " + config.CENTRE_NAME)
st.caption("Milk collection, fat/SNF pricing and fortnightly farmer payments")


# ------------------------------------------------------------------ helpers
def show_table(rows):
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    else:
        st.info("No records found.")


def farmer_label(farmer):
    return f"{farmer['farmer_id']} - {farmer['name']} ({farmer['village']})"


def pick_farmer(label, key):
    """Selectbox of farmers; returns the chosen farmer dictionary or None."""
    farmers = farmer_module.get_farmers()
    if not farmers:
        st.warning("Register a farmer first.")
        return None
    options = {farmer_label(f): f for f in farmers}
    return options[st.selectbox(label, list(options), key=key)]


def pick_range(key, default_start, default_end):
    """Date range input that always returns (start_iso, end_iso) or None."""
    chosen = st.date_input("Date range", value=(default_start, default_end), key=key)
    if isinstance(chosen, tuple) and len(chosen) == 2:
        return chosen[0].isoformat(), chosen[1].isoformat()
    st.info("Select both a start and an end date.")
    return None


def default_range():
    """Last 15 days of recorded data (or today if there is none)."""
    latest = collection.latest_entry_date()
    end = date.fromisoformat(latest) if latest else date.today()
    return end.replace(day=1) if end.day <= 15 else end.replace(day=16), end


menu = st.sidebar.radio(
    "Menu", ["Dashboard", "Farmers", "Milk Collection", "Payments", "Reports"]
)
st.sidebar.divider()
st.sidebar.caption("Rates are set in config.py")
for milk, rule in config.MILK_RULES.items():
    st.sidebar.caption(f"{milk}: Rs {rule['fat_rate']}/fat pt + Rs {rule['snf_rate']}/SNF pt")

# ------------------------------------------------------------------ dashboard
if menu == "Dashboard":
    st.header("Dashboard")
    latest = collection.latest_entry_date()
    day = st.date_input(
        "Show summary for", value=date.fromisoformat(latest) if latest else date.today(),
        max_value=date.today(),
    ).isoformat()
    todays = collection.get_entries(day, day)
    summary = reports.summarise_entries(todays)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered farmers", len(farmer_module.get_farmers()))
    c2.metric("Litres collected", summary["total_litres"])
    c3.metric("Amount payable (Rs)", summary["gross_amount"])
    c4.metric("Low quality samples", summary["low_quality_entries"])

    left, right = st.columns(2)
    with left:
        st.subheader("Litres by shift")
        split = reports.shift_split(day)
        st.dataframe(pd.DataFrame({"Shift": list(split), "Litres": list(split.values())}),
                     hide_index=True)
    with right:
        st.subheader("Average quality")
        st.write(f"Average fat: **{summary['avg_fat']} %**")
        st.write(f"Average SNF: **{summary['avg_snf']} %**")
        st.write(f"Average rate: **Rs {summary['avg_rate']} / litre**")

    st.subheader("Daily litres (current fortnight)")
    start, end, _ = reports.get_fortnight(day)
    trend = reports.daily_totals(start, end)
    if trend:
        st.bar_chart(pd.DataFrame(trend).set_index("date")["litres"])
    else:
        st.info("No data for this fortnight.")

# ------------------------------------------------------------------ farmers
elif menu == "Farmers":
    st.header("Farmer Management")
    tab_add, tab_view, tab_edit, tab_del = st.tabs(["Add", "View / Search", "Update", "Delete"])

    with tab_add:
        with st.form("add_farmer"):
            name = st.text_input("Farmer name")
            phone = st.text_input("Phone (10 digits)")
            village = st.text_input("Village")
            milk_type = st.selectbox("Milk type", list(config.MILK_RULES))
            if st.form_submit_button("Register farmer"):
                try:
                    f = farmer_module.add_farmer(name, phone, village, milk_type)
                    st.success(f"Farmer registered with ID {f['farmer_id']}.")
                except ValueError as error:
                    st.error(str(error))

    with tab_view:
        text = st.text_input("Search by name, village or phone")
        rows = farmer_module.search_farmers(text)
        show_table(rows)
        if rows:
            st.download_button("Download CSV", pd.DataFrame(rows).to_csv(index=False),
                               "farmers.csv", "text/csv")

    with tab_edit:
        farmer = pick_farmer("Select farmer", "edit_farmer")
        if farmer:
            key = f"edit_{farmer['farmer_id']}"
            name = st.text_input("Name", farmer["name"], key=key + "n")
            phone = st.text_input("Phone", farmer["phone"], key=key + "p")
            village = st.text_input("Village", farmer["village"], key=key + "v")
            types = list(config.MILK_RULES)
            milk_type = st.selectbox("Milk type", types, index=types.index(farmer["milk_type"]),
                                     key=key + "m")
            if st.button("Update farmer"):
                try:
                    farmer_module.update_farmer(farmer["farmer_id"], name, phone, village, milk_type)
                    st.success("Farmer updated. (New milk type applies to future entries.)")
                except ValueError as error:
                    st.error(str(error))

    with tab_del:
        farmer = pick_farmer("Select farmer to delete", "del_farmer")
        if farmer and st.button("Delete farmer"):
            try:
                farmer_module.delete_farmer(farmer["farmer_id"])
                st.success("Farmer deleted.")
            except ValueError as error:
                st.error(str(error))

# ------------------------------------------------------------------ milk collection
elif menu == "Milk Collection":
    st.header("Milk Collection")
    tab_add, tab_view, tab_edit, tab_del = st.tabs(
        ["Record Entry", "View Entries", "Correct Entry", "Delete Entry"])

    with tab_add:
        farmer = pick_farmer("Farmer", "entry_farmer")
        if farmer:
            c1, c2 = st.columns(2)
            entry_date = c1.date_input("Date", value=date.today(), max_value=date.today(),
                                       key="entry_date")
            shift = c2.radio("Shift", config.SHIFTS, horizontal=True, key="entry_shift")
            c3, c4, c5 = st.columns(3)
            litres = c3.number_input("Litres", min_value=0.0, value=10.0, step=0.5, key="entry_l")
            fat = c4.number_input("Fat %", min_value=0.0, value=4.0, step=0.1, key="entry_f")
            snf = c5.number_input("SNF %", min_value=0.0, value=8.5, step=0.1, key="entry_s")

            # Live preview (works because these inputs are not inside a form)
            rate, quality = pricing.calculate_rate(farmer["milk_type"], fat, snf)
            st.info(f"Rate: Rs {rate}/litre  |  Amount: Rs {pricing.calculate_amount(litres, rate)}"
                    f"  |  Quality: {quality}  ({farmer['milk_type']} milk)")
            if st.button("Save entry"):
                try:
                    e = collection.add_entry(farmer["farmer_id"], entry_date, shift, litres, fat, snf)
                    st.success(f"Entry {e['entry_id']} saved. Amount Rs {e['amount']}.")
                except ValueError as error:
                    st.error(str(error))

    with tab_view:
        start_default, end_default = default_range()
        span = pick_range("view_range", start_default, end_default)
        names = {f["farmer_id"]: f["name"] for f in farmer_module.get_farmers()}
        c1, c2 = st.columns(2)
        who = c1.selectbox("Farmer filter", ["All"] + [farmer_label(f) for f in farmer_module.get_farmers()])
        shift_f = c2.selectbox("Shift filter", ["All"] + config.SHIFTS)
        if span:
            fid = None if who == "All" else int(who.split(" - ")[0])
            rows = collection.get_entries(span[0], span[1], fid, None if shift_f == "All" else shift_f)
            rows = [dict(r, farmer=names.get(r["farmer_id"], "?")) for r in rows]
            show_table(rows)
            if rows:
                st.write(f"**{len(rows)} entries, {sum(r['litres'] for r in rows):.1f} litres, "
                         f"Rs {sum(r['amount'] for r in rows):.2f}**")

    with tab_edit:
        entry_id = st.number_input("Entry ID to correct", min_value=1, step=1, key="fix_id")
        match = [e for e in collection.iter_entries() if e["entry_id"] == int(entry_id)]
        if match:
            e = match[0]
            st.write(f"{e['date']} {e['shift']} - farmer {e['farmer_id']}")
            litres = st.number_input("Litres", 0.0, value=e["litres"], step=0.5, key=f"fl{entry_id}")
            fat = st.number_input("Fat %", 0.0, value=e["fat"], step=0.1, key=f"ff{entry_id}")
            snf = st.number_input("SNF %", 0.0, value=e["snf"], step=0.1, key=f"fs{entry_id}")
            if st.button("Update entry"):
                try:
                    collection.update_entry(entry_id, litres, fat, snf)
                    st.success("Entry corrected; rate and amount recalculated.")
                except ValueError as error:
                    st.error(str(error))
        else:
            st.info("Entry not found.")

    with tab_del:
        entry_id = st.number_input("Entry ID to delete", min_value=1, step=1, key="del_id")
        if st.button("Delete entry"):
            if collection.delete_entry(entry_id):
                st.success("Entry deleted.")
            else:
                st.warning("Entry not found.")

# ------------------------------------------------------------------ payments
elif menu == "Payments":
    st.header("Fortnightly Payments")
    _, end_default = default_range()
    any_day = st.date_input("Any date inside the fortnight", value=end_default)
    start, end, label = reports.get_fortnight(any_day)
    st.subheader(f"Period: {label}")

    statements = reports.period_statements(start, end)
    show_table(statements)
    if statements:
        total = round(sum(s["gross_amount"] for s in statements), 2)
        litres = round(sum(s["total_litres"] for s in statements), 2)
        st.success(f"Total milk: {litres} litres  |  Total payable: Rs {total}")
        st.download_button("Download statement CSV", pd.DataFrame(statements).to_csv(index=False),
                           f"payments_{start}_{end}.csv", "text/csv")

        st.divider()
        st.subheader("Individual payment slip")
        farmer = pick_farmer("Farmer", "slip_farmer")
        deduction = st.number_input("Deduction (cattle feed / advance) in Rs", min_value=0.0, step=50.0)
        if farmer:
            slip = reports.payment_slip_text(farmer, start, end, deduction)
            st.code(slip, language=None)
            st.download_button("Download slip", slip, f"slip_{farmer['farmer_id']}_{start}.txt")

# ------------------------------------------------------------------ reports
elif menu == "Reports":
    st.header("Reports")
    start_default, end_default = default_range()
    span = pick_range("report_range", start_default, end_default)
    if span:
        tab_top, tab_quality, tab_trend = st.tabs(["Top Suppliers", "Quality Alerts", "Daily Trend"])
        with tab_top:
            limit = st.slider("How many suppliers", 1, 10, 5)
            top = reports.top_suppliers(span[0], span[1], limit)
            show_table(top)
            if top:
                st.bar_chart(pd.DataFrame(top).set_index("name")["total_litres"])
        with tab_quality:
            alerts = reports.quality_alerts(span[0], span[1])
            if alerts:
                st.warning(f"{len(alerts)} low quality sample(s) found.")
            show_table(alerts)
        with tab_trend:
            trend = reports.daily_totals(span[0], span[1])
            show_table(trend)
            if trend:
                st.line_chart(pd.DataFrame(trend).set_index("date")["litres"])
