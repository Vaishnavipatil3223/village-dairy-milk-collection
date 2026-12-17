# Village Dairy Milk Collection & Payment Calculator

## 1. Project Title
**Village Dairy Milk Collection & Payment Calculator** - a Python + Streamlit application for a village milk collection centre.

## 2. Project Overview
Dairy farmers bring milk to a collection centre every morning and evening. The centre measures the quantity (litres) and quality (**fat %** and **SNF %** - Solids-Not-Fat), decides a price for each delivery, and pays the farmers every fortnight. This project automates that whole process: farmer registry, daily entries, automatic pricing, fortnightly payment statements, printable payment slips and quality/supplier reports.

## 3. Problem Statement
Small dairy centres record milk in paper registers and calculate rates with a calculator. This causes calculation mistakes, disputes over payments, slow fortnightly settlement and no easy way to spot low-quality milk or top suppliers. A simple, accurate and easy-to-use software tool is needed.

## 4. Objectives
- Register and manage farmers (add, search, update, delete).
- Record milk collection per farmer, per date and shift.
- Calculate the rate automatically from fat % and SNF % (with a low-quality penalty).
- Generate fortnightly payment statements and individual payment slips.
- Produce reports: top suppliers, low-quality alerts, daily collection trend.
- Practise modular, function-based Python with validation and error handling.

## 5. Technologies Used
| Technology | Purpose |
|---|---|
| Python 3.10+ | Core logic (functions and modules, no classes) |
| Streamlit | Browser-based user interface |
| Pandas | Showing tables and exporting CSV |
| `csv` module | Storing data in plain CSV files (no database needed) |
| `unittest` | Automated tests |

Python concepts: functions, modules/packages, lists and dictionaries, list comprehensions, `lambda` sorting, **generator with `yield`**, file I/O, exception handling, `datetime`.

## 6. Project Features
- **Dashboard** - litres, amount, low-quality samples, shift split, daily chart for a chosen day.
- **Farmer management** - add, view/search, update, delete (delete is blocked if the farmer has entries).
- **Milk collection** - record entry with live rate preview, filter and view, correct an entry, delete an entry.
- **Automatic pricing** - `rate = fat% x fat_rate + SNF% x snf_rate`; separate rules for COW and BUFFALO; 5 % penalty for low-quality milk.
- **Payments** - fortnight (1-15 / 16-end) statement for all farmers, deductions (cattle feed / advance), net payable, downloadable CSV and text slip.
- **Reports** - top suppliers, quality alerts, daily trend charts.
- **Validation** - 10-digit phone, unique phone, litres/fat/SNF limits, no future dates, no duplicate entry for the same farmer + date + shift.

## 7. Folder Structure
```
dairy_milk_project/
|-- app.py                  # Streamlit user interface
|-- config.py               # Paths, milk rates, limits (no secrets)
|-- requirements.txt        # Dependencies
|-- README.md
|-- backend/
|   |-- __init__.py
|   |-- storage.py          # Safe CSV read/write helpers
|   |-- validators.py       # Input validation functions
|   |-- pricing.py          # Rate and amount calculation
|   |-- farmers.py          # Farmer CRUD
|   |-- collection.py       # Milk entries (generator + CRUD)
|   |-- reports.py          # Fortnight statements, slips, reports
|-- data/
|   |-- farmers.csv         # Sample data: 8 farmers
|   |-- milk_collection.csv # Sample data: 231 entries (1-16 Dec 2026)
|-- tests/
    |-- test_backend.py     # 8 automated tests
```

## 8. Installation Instructions
1. Install **Python 3.10 or newer** (`python --version`).
2. Open a terminal in the project folder.
3. (Recommended) create a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Windows)
   source .venv/bin/activate     (Linux / macOS)
   ```
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
No database, API key or `.env` file is required.

## 9. How to Run the Project
```
streamlit run app.py
```
The browser opens at `http://localhost:8501`. Use the sidebar menu to move between Dashboard, Farmers, Milk Collection, Payments and Reports.

If `streamlit` is not recognised, use `python -m streamlit run app.py`.

Run the tests (optional):
```
python -m unittest discover tests -v
```
To start with empty data, delete the two CSV files in `data/`; they are recreated automatically with headers.

## 10. Sample Inputs and Outputs
**Rate calculation (COW milk)** - Input: 10 litres, fat 4.0 %, SNF 8.5 %
```
Rate   = 4.0 x 5.5 + 8.5 x 1.5 = 22.00 + 12.75 = Rs 34.75 / litre
Amount = 10 x 34.75              = Rs 347.50      Quality: OK
```
**Low quality (COW milk)** - fat 2.5 % is below the minimum 3.0 %, so the rate is 5 % lower: `(13.75 + 12.75) x 0.95 = Rs 25.18`, quality = LOW.

**Fortnight statement, 2026-12-01 to 2026-12-15 (from the sample data)**

| Farmer | Litres | Avg Fat | Avg SNF | Avg Rate | Gross (Rs) |
|---|---|---|---|---|---|
| Ramesh Patil | 205.2 | 4.03 | 8.63 | 35.13 | 7208.76 |
| Sunita Jadhav | 107.4 | 7.14 | 9.10 | 55.07 | 5914.54 |
| Kavita Shinde | 148.8 | 7.19 | 9.06 | 55.26 | 8222.29 |
| Bhaskar Gaikwad | 98.3 | 3.72 | 8.58 | 33.04 | 3247.35 |

**Payment slip (end of the slip, deduction Rs 200)**
```
Total litres      : 205.20
Average fat / SNF : 4.03 / 8.63
Gross amount      : Rs. 7208.76
Deduction         : Rs. 200.00
NET PAYABLE       : Rs. 7008.76
```
The Quality Alerts report lists 9 low-quality samples for the same fortnight.

## 11. Explanation of Important Files
| File | Role |
|---|---|
| `config.py` | One place for file paths, milk rates, penalty and validation limits. Change rates here, not in code. |
| `backend/storage.py` | `read_csv`, `write_csv` (writes to a temp file then replaces, so data is not corrupted), `next_id`. |
| `backend/validators.py` | Cleans and checks every input; raises `ValueError` with a friendly message. |
| `backend/pricing.py` | `calculate_rate`, `calculate_amount`, quality check. |
| `backend/farmers.py` | `add_farmer`, `get_farmers`, `search_farmers`, `update_farmer`, `delete_farmer`. |
| `backend/collection.py` | `iter_entries` (generator using `yield`), `add_entry`, `get_entries`, `update_entry`, `delete_entry`. The rate is stored with each entry, so later rate changes never alter old payments. |
| `backend/reports.py` | Fortnight dates, weighted averages, statements, top suppliers (lambda sort), slips. |
| `app.py` | Streamlit screens; calls backend functions and shows errors with `st.error`. |
| `tests/test_backend.py` | Checks pricing, validation, duplicate prevention, delete rules and statements. |

**Possible viva questions:** Why store the rate with every entry? Why are fat and SNF averaged weighted by litres? What does `yield` do in `iter_entries`? Why is a farmer with entries not deletable? How is a fortnight calculated?

## 12. Future Enhancements
- Use MySQL or SQLite instead of CSV files.
- Login for centre staff and a read-only farmer view.
- Weekly rate charts and monthly bonus for consistently high quality.
- SMS or WhatsApp payment notifications.
- PDF payment slips and bank-transfer export.
- Support for milk bought from a chilling centre and sold to a dairy plant (profit report).
- Automatic reading of fat/SNF values from a milk analyser device.
